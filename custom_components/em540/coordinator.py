"""DataUpdateCoordinator for the EM540 integration."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import Register, SensorDef, select_sensors

_LOGGER = logging.getLogger(__name__)

# Conservative upper bound for batched reads. Modbus FC04/FC03 allow up to 125
# words, but some devices truncate; 100 is a safe default.
_MAX_BATCH_WORDS = 100
# Gap (in words) between adjacent register requests that we are willing to
# bridge in a single batch. Reads slightly more than needed but saves
# round trips when the meter has small holes in the address space.
_BATCH_GAP_TOLERANCE = 8


def _words_for(data_type: str) -> int:
    return {"int16": 1, "uint16": 1, "int32": 2, "int64": 4}[data_type]


def _build_batches(regs: list[Register]) -> list[tuple[int, int, int]]:
    """Group registers into (function, start, count) reads."""
    batches: list[tuple[int, int, int]] = []
    # Single-read registers always get their own request, never batched.
    for r in regs:
        if r.single_read:
            batches.append((r.function, r.address, _words_for(r.data_type)))

    by_function: dict[int, list[Register]] = {}
    for r in regs:
        if r.single_read:
            continue
        by_function.setdefault(r.function, []).append(r)
    for function, group in by_function.items():
        items = sorted({(r.address, _words_for(r.data_type)) for r in group})
        cur_start: int | None = None
        cur_end: int | None = None
        for addr, words in items:
            if cur_start is None:
                cur_start, cur_end = addr, addr + words
                continue
            assert cur_end is not None
            extends_to = max(cur_end, addr + words)
            if addr <= cur_end + _BATCH_GAP_TOLERANCE and (extends_to - cur_start) <= _MAX_BATCH_WORDS:
                cur_end = extends_to
            else:
                batches.append((function, cur_start, cur_end - cur_start))
                cur_start, cur_end = addr, addr + words
        if cur_start is not None and cur_end is not None:
            batches.append((function, cur_start, cur_end - cur_start))
    return batches


def _decode(reg: Register, raw: dict[int, int]) -> int | None:
    """Combine raw register words into a signed/unsigned scalar."""
    addr = reg.address
    if reg.data_type in ("int16", "uint16"):
        v = raw.get(addr)
        if v is None:
            return None
        if reg.data_type == "int16" and v >= 0x8000:
            v -= 0x10000
        return v
    if reg.data_type == "int32":
        w0, w1 = raw.get(addr), raw.get(addr + 1)
        if w0 is None or w1 is None:
            return None
        v = (w1 << 16) | w0 if reg.swap_word else (w0 << 16) | w1
        if v >= 0x80000000:
            v -= 0x100000000
        return v
    if reg.data_type == "int64":
        words = [raw.get(addr + i) for i in range(4)]
        if any(w is None for w in words):
            return None
        if reg.swap_word:
            v = sum(w << (16 * i) for i, w in enumerate(words))
        else:
            v = (words[0] << 48) | (words[1] << 32) | (words[2] << 16) | words[3]
        if v >= 0x8000000000000000:
            v -= 0x10000000000000000
        return v
    raise ValueError(f"Unknown data_type: {reg.data_type}")


class EM540Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the EM540 meter and distributes values to all sensors."""

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        host: str,
        port: int,
        slave: int,
        scan_interval: int,
        reduced: bool,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="em540",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.host = host
        self.port = port
        self.slave = slave
        self.reduced = reduced
        self.sensors: list[SensorDef] = select_sensors(reduced)
        self._batches = _build_batches(
            [s.register for s in self.sensors if s.register is not None]
        )
        self._client: AsyncModbusTcpClient | None = None
        self._slave_kwarg: str | None = None  # detected: "device_id" or "slave"

    async def _ensure_connected(self) -> AsyncModbusTcpClient:
        if self._client is None:
            self._client = AsyncModbusTcpClient(host=self.host, port=self.port, timeout=5)
        if not self._client.connected:
            await self._client.connect()
        if not self._client.connected:
            raise UpdateFailed(f"Cannot connect to {self.host}:{self.port}")
        return self._client

    async def _read(self, client: AsyncModbusTcpClient, function: int, start: int, count: int):
        """Read registers, handling pymodbus slave/device_id kwarg rename."""
        reader = client.read_input_registers if function == 4 else client.read_holding_registers
        if self._slave_kwarg:
            return await reader(address=start, count=count, **{self._slave_kwarg: self.slave})
        try:
            resp = await reader(address=start, count=count, device_id=self.slave)
            self._slave_kwarg = "device_id"
            return resp
        except TypeError:
            resp = await reader(address=start, count=count, slave=self.slave)
            self._slave_kwarg = "slave"
            return resp

    async def _async_update_data(self) -> dict[str, Any]:
        client = await self._ensure_connected()
        raw: dict[int, int] = {}
        try:
            for function, start, count in self._batches:
                resp = await self._read(client, function, start, count)
                if resp.isError():
                    raise UpdateFailed(
                        f"Modbus error fc{function} 0x{start:04X}/{count}: {resp}"
                    )
                for i, val in enumerate(resp.registers):
                    raw[start + i] = val
        except ModbusException as err:
            raise UpdateFailed(str(err)) from err

        result: dict[str, Any] = {}
        # First pass: register-backed sensors.
        for s in self.sensors:
            if s.register is None:
                continue
            try:
                v = _decode(s.register, raw)
            except Exception:  # pragma: no cover - defensive
                _LOGGER.exception("Decode failed for %s", s.key)
                v = None
            if v is None:
                result[s.key] = None
            elif s.scale != 1.0:
                result[s.key] = v * s.scale
            else:
                result[s.key] = v
        # Second pass: derived sensors.
        for s in self.sensors:
            if s.register is not None:
                continue
            src = result.get(s.source_key) if s.source_key else None
            try:
                result[s.key] = s.transform(src) if s.transform else src
            except Exception:  # pragma: no cover
                _LOGGER.exception("Transform failed for %s", s.key)
                result[s.key] = None
        return result

    async def async_shutdown(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
