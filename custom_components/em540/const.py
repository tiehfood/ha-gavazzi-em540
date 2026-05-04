"""Constants and register map for the EM540 integration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass

DOMAIN = "em540"
MANUFACTURER = "Carlo Gavazzi"
MODEL = "EM540"

CONF_SLAVE = "slave"
CONF_REDUCED = "reduced"

DEFAULT_PORT = 502
DEFAULT_SLAVE = 1
DEFAULT_SCAN_INTERVAL = 10


@dataclass(frozen=True)
class Register:
    address: int
    data_type: str  # "int16" | "uint16" | "int32" | "int64"
    swap_word: bool = True  # EM540 transmits multi-word values low-word first
    function: int = 4       # 4 = read input, 3 = read holding
    # Some registers (e.g. firmware version, active tariff) are documented
    # as "read one word at a time" and reject batched reads.
    single_read: bool = False


@dataclass(frozen=True)
class SensorDef:
    key: str
    name: str
    register: Register | None
    scale: float = 1.0
    unit: str | None = None
    device_class: SensorDeviceClass | str | None = None
    state_class: SensorStateClass | str | None = None
    precision: int | None = None
    in_reduced: bool = False
    # Derived sensors compute their value from another sensor's value.
    source_key: str | None = None
    transform: Callable[[Any], Any] | None = None


def _decode_fw(v: int | None) -> str | None:
    if v is None:
        return None
    if v < 0:
        return "unknown"
    return f"{(v // 256) // 16}.{(v // 256) % 16}.{v % 256}"


def _tariff_name(v: int | None) -> str | None:
    if v is None:
        return None
    return {0: "none", 1: "tariff 1", 2: "tariff 2"}.get(v, "unknown")


def _measuring_system(v: int | None) -> str | None:
    if v is None:
        return None
    return {0: "3Pn", 1: "3P", 2: "2P"}.get(v, "unknown")


def _i16(addr: int) -> Register:
    return Register(addr, "int16")


def _u16(addr: int, function: int = 4) -> Register:
    return Register(addr, "uint16", function=function)


def _i32(addr: int) -> Register:
    return Register(addr, "int32", swap_word=True)


def _i64(addr: int) -> Register:
    return Register(addr, "int64", swap_word=True)


# Sensor definitions. `in_reduced=True` means the sensor is also exposed
# in the reduced configuration. Per user spec, the reduced set excludes
# voltage, apparent power, reactive power, reactive energy, power factor,
# phase sequence, exported energy, detailed Wh sensors, and Measuring System.
SENSORS: list[SensorDef] = [
    # ---- Phase-to-neutral voltages (FULL) ----
    SensorDef("voltage_l1_n", "Voltage L1-N", _i32(0x0000), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    SensorDef("voltage_l2_n", "Voltage L2-N", _i32(0x0002), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    SensorDef("voltage_l3_n", "Voltage L3-N", _i32(0x0004), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    # ---- Phase-to-phase voltages (FULL) ----
    SensorDef("voltage_l1_l2", "Voltage L1-L2", _i32(0x0006), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    SensorDef("voltage_l2_l3", "Voltage L2-L3", _i32(0x0008), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    SensorDef("voltage_l3_l1", "Voltage L3-L1", _i32(0x000A), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    # ---- Currents (REDUCED) ----
    SensorDef("current_l1", "Current L1", _i32(0x000C), 0.001, "A",
              SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT, 3, in_reduced=True),
    SensorDef("current_l2", "Current L2", _i32(0x000E), 0.001, "A",
              SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT, 3, in_reduced=True),
    SensorDef("current_l3", "Current L3", _i32(0x0010), 0.001, "A",
              SensorDeviceClass.CURRENT, SensorStateClass.MEASUREMENT, 3, in_reduced=True),
    # ---- Active power per phase (REDUCED) ----
    SensorDef("active_power_l1", "Active Power L1", _i32(0x0012), 0.1, "W",
              SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    SensorDef("active_power_l2", "Active Power L2", _i32(0x0014), 0.1, "W",
              SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    SensorDef("active_power_l3", "Active Power L3", _i32(0x0016), 0.1, "W",
              SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    # ---- Apparent power per phase (FULL) ----
    SensorDef("apparent_power_l1", "Apparent Power L1", _i32(0x0018), 0.1, "VA",
              SensorDeviceClass.APPARENT_POWER, SensorStateClass.MEASUREMENT, 1),
    SensorDef("apparent_power_l2", "Apparent Power L2", _i32(0x001A), 0.1, "VA",
              SensorDeviceClass.APPARENT_POWER, SensorStateClass.MEASUREMENT, 1),
    SensorDef("apparent_power_l3", "Apparent Power L3", _i32(0x001C), 0.1, "VA",
              SensorDeviceClass.APPARENT_POWER, SensorStateClass.MEASUREMENT, 1),
    # ---- Reactive power per phase (FULL) ----
    SensorDef("reactive_power_l1", "Reactive Power L1", _i32(0x001E), 0.1, "var",
              SensorDeviceClass.REACTIVE_POWER, SensorStateClass.MEASUREMENT, 1),
    SensorDef("reactive_power_l2", "Reactive Power L2", _i32(0x0020), 0.1, "var",
              SensorDeviceClass.REACTIVE_POWER, SensorStateClass.MEASUREMENT, 1),
    SensorDef("reactive_power_l3", "Reactive Power L3", _i32(0x0022), 0.1, "var",
              SensorDeviceClass.REACTIVE_POWER, SensorStateClass.MEASUREMENT, 1),
    # ---- System voltages (FULL) ----
    SensorDef("voltage_l_n_sys", "Voltage L-N sys", _i32(0x0024), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    SensorDef("voltage_l_l_sys", "Voltage L-L sys", _i32(0x0026), 0.1, "V",
              SensorDeviceClass.VOLTAGE, SensorStateClass.MEASUREMENT, 1),
    # ---- System power (REDUCED for active; FULL for VA/var) ----
    SensorDef("active_power_sys", "Active Power sys", _i32(0x0028), 0.1, "W",
              SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    SensorDef("apparent_power_sys", "Apparent Power sys", _i32(0x002A), 0.1, "VA",
              SensorDeviceClass.APPARENT_POWER, SensorStateClass.MEASUREMENT, 1),
    SensorDef("reactive_power_sys", "Reactive Power sys", _i32(0x002C), 0.1, "var",
              SensorDeviceClass.REACTIVE_POWER, SensorStateClass.MEASUREMENT, 1),
    # ---- Power factor (FULL) ----
    SensorDef("power_factor_l1", "Power Factor L1", _i16(0x002E), 0.001, None,
              SensorDeviceClass.POWER_FACTOR, SensorStateClass.MEASUREMENT, 3),
    SensorDef("power_factor_l2", "Power Factor L2", _i16(0x002F), 0.001, None,
              SensorDeviceClass.POWER_FACTOR, SensorStateClass.MEASUREMENT, 3),
    SensorDef("power_factor_l3", "Power Factor L3", _i16(0x0030), 0.001, None,
              SensorDeviceClass.POWER_FACTOR, SensorStateClass.MEASUREMENT, 3),
    SensorDef("power_factor_sys", "Power Factor sys", _i16(0x0031), 0.001, None,
              SensorDeviceClass.POWER_FACTOR, SensorStateClass.MEASUREMENT, 3),
    # ---- Phase sequence (FULL) ----
    SensorDef("phase_sequence", "Phase Sequence", _i16(0x0032)),
    # ---- Frequency (REDUCED) ----
    SensorDef("frequency", "Frequency", _i16(0x0033), 0.1, "Hz",
              SensorDeviceClass.FREQUENCY, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    # ---- Energy totals ----
    SensorDef("energy_imported_total", "Energy Imported Total", _i32(0x0034), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    SensorDef("reactive_energy_imported_total", "Reactive Energy Imported Total",
              _i32(0x0036), 0.1, "kvarh", None, SensorStateClass.TOTAL_INCREASING, 1),
    # ---- Demand (REDUCED) ----
    SensorDef("active_power_demand_sys", "Active Power Demand sys", _i32(0x0038), 0.1, "W",
              SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    SensorDef("active_power_demand_sys_max", "Active Power Demand sys MAX", _i32(0x003A), 0.1, "W",
              SensorDeviceClass.POWER, SensorStateClass.MEASUREMENT, 1, in_reduced=True),
    # ---- Partial energy ----
    SensorDef("energy_imported_partial", "Energy Imported Partial", _i32(0x003C), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    SensorDef("reactive_energy_imported_partial", "Reactive Energy Imported Partial",
              _i32(0x003E), 0.1, "kvarh", None, SensorStateClass.TOTAL_INCREASING, 1),
    # ---- Energy per phase (REDUCED) ----
    SensorDef("energy_imported_l1", "Energy Imported L1", _i32(0x0040), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    SensorDef("energy_imported_l2", "Energy Imported L2", _i32(0x0042), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    SensorDef("energy_imported_l3", "Energy Imported L3", _i32(0x0044), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    # ---- Tariff energy (REDUCED) ----
    SensorDef("energy_imported_tariff_1", "Energy Imported Tariff 1", _i32(0x0046), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    SensorDef("energy_imported_tariff_2", "Energy Imported Tariff 2", _i32(0x0048), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1, in_reduced=True),
    # ---- Energy exported (FULL) ----
    SensorDef("energy_exported_total", "Energy Exported Total", _i32(0x004E), 0.1, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 1),
    # ---- Run hour meters (REDUCED) ----
    SensorDef("run_hour_meter", "Run Hour Meter", _i32(0x005A), 0.01, "h",
              SensorDeviceClass.DURATION, SensorStateClass.TOTAL_INCREASING, 2, in_reduced=True),
    SensorDef("run_hour_meter_kwh_neg", "Run Hour Meter kWh (-)", _i32(0x005C), 0.01, "h",
              SensorDeviceClass.DURATION, SensorStateClass.TOTAL_INCREASING, 2, in_reduced=True),
    # ---- Active tariff (REDUCED) — Table 4.3, read one word at a time ----
    SensorDef("active_tariff", "Active Tariff",
              Register(0x0301, "int16", single_read=True), in_reduced=True),
    # ---- Firmware (REDUCED) — Table 4.3, read one word at a time ----
    SensorDef("firmware_version_raw", "Firmware Version Raw",
              Register(0x0302, "uint16", single_read=True), in_reduced=True),
    # ---- High-resolution Wh totals (FULL) ----
    SensorDef("energy_imported_total_wh", "Energy Imported Total (Wh)", _i64(0x0500), 0.001, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 3),
    SensorDef("energy_imported_l1_wh", "Energy Imported L1 (Wh)", _i64(0x0510), 0.001, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 3),
    SensorDef("energy_imported_l2_wh", "Energy Imported L2 (Wh)", _i64(0x0514), 0.001, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 3),
    SensorDef("energy_imported_l3_wh", "Energy Imported L3 (Wh)", _i64(0x0518), 0.001, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 3),
    SensorDef("energy_exported_total_wh", "Energy Exported Total (Wh)", _i64(0x051C), 0.001, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 3),
    SensorDef("energy_exported_partial_wh", "Energy Exported Partial (Wh)", _i64(0x0520), 0.001, "kWh",
              SensorDeviceClass.ENERGY, SensorStateClass.TOTAL_INCREASING, 3),
    # ---- High-res frequency & life counter (REDUCED) ----
    SensorDef("frequency_high_res", "Frequency (high-res)", _i32(0x053C), 0.001, "Hz",
              SensorDeviceClass.FREQUENCY, SensorStateClass.MEASUREMENT, 3, in_reduced=True),
    SensorDef("run_hour_life_counter", "Run Hour Life Counter", _i32(0x053E), 0.01, "h",
              SensorDeviceClass.DURATION, SensorStateClass.TOTAL_INCREASING, 2, in_reduced=True),
    # ---- Measuring system (FULL, holding register) — single-word ----
    SensorDef("measuring_system", "Measuring System",
              Register(0x1002, "uint16", function=3, single_read=True)),
    # ---- Derived sensors (no register; transform of another sensor) ----
    SensorDef("firmware_version", "Firmware Version", None,
              source_key="firmware_version_raw", transform=_decode_fw, in_reduced=True),
    SensorDef("active_tariff_name", "Active Tariff Name", None,
              source_key="active_tariff", transform=_tariff_name, in_reduced=True),
    SensorDef("measuring_system_mode", "Measuring System Mode", None,
              source_key="measuring_system", transform=_measuring_system),
]


def select_sensors(reduced: bool) -> list[SensorDef]:
    """Return sensors to expose for the chosen mode."""
    if reduced:
        return [s for s in SENSORS if s.in_reduced]
    return list(SENSORS)
