"""Sensor platform for the EM540 integration."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL, SensorDef
from .coordinator import EM540Coordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: EM540Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        EM540Sensor(coordinator, entry, s) for s in coordinator.sensors
    )


class EM540Sensor(CoordinatorEntity[EM540Coordinator], SensorEntity):
    """A single sensor exposed by the EM540 meter."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: EM540Coordinator,
        entry: ConfigEntry,
        sensor: SensorDef,
    ) -> None:
        super().__init__(coordinator)
        self._sensor = sensor
        self._entry_id = entry.entry_id
        self._attr_unique_id = f"{entry.entry_id}_{sensor.key}"
        self._attr_name = sensor.name
        self._attr_native_unit_of_measurement = sensor.unit
        self._attr_device_class = sensor.device_class
        self._attr_state_class = sensor.state_class
        if sensor.precision is not None:
            self._attr_suggested_display_precision = sensor.precision

    @property
    def device_info(self) -> DeviceInfo:
        sw = None
        if self.coordinator.data:
            sw = self.coordinator.data.get("firmware_version")
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name=self.coordinator.config_entry.title if self.coordinator.config_entry else "EM540",
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=sw,
        )

    @property
    def native_value(self):
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._sensor.key)
