from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfTemperature, UnitOfMass, PERCENTAGE
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN
from .values import FIELDS


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data.coordinator
    # Subsequent invalid/missing or stale readings are unavailable, never coerced to zero.
    # All documented sensor fields are created so initially inactive channels can appear later.
    async_add_entities([EstymaSensor(coordinator, entry.title, key, field) for key, field in FIELDS.items()])


class EstymaSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, device_name, key, field):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = field.name
        self._attr_unique_id = f"{coordinator.device_id}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, coordinator.device_id)}, name=device_name, manufacturer="Estyma", model="IGNEO / videNET", configuration_url="https://net.estyma.pl")
        if field.unit == "°C":
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif field.unit == "kg":
            self._attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
            self._attr_device_class = SensorDeviceClass.WEIGHT
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif field.unit == "%":
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif field.unit == "count":
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def available(self):
        data = self.coordinator.data or {}
        return super().available and bool(data.get("fresh")) and data.get("values", {}).get(self.key) is not None

    @property
    def native_value(self):
        if not self.available:
            return None
        return self.coordinator.data["values"].get(self.key)
