"""Inverter and optional grid meter sensors."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo
from .protocol import FIELDS, ATTRS, available_fields
from .meter import METER_FIELDS

DOMAIN = 'solplanet_local'

ICONS = {
    'falownik': 'mdi:solar-power',
    'falownik_temperatura': 'mdi:thermometer',
    'falownik_czas_pracy': 'mdi:clock-outline',
    'falownik_awaria': 'mdi:alert-circle-outline',
    **{key: 'mdi:flash' for key in FIELDS if key.endswith('_v')},
    **{key: 'mdi:current-ac' for key in FIELDS if '_acf' in key and key.endswith('_a')},
    'falownik_pv1_a': 'mdi:current-dc',
}


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    fields = available_fields(coordinator.data.raw)
    entities = [LegacyMirror(coordinator, key, field) for key, field in fields.items()]
    if coordinator.meter is not None:
        entities.extend(GridSensor(coordinator.meter, key) for key in METER_FIELDS)
    async_add_entities(entities)

class LegacyMirror(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = False

    def __init__(self, coordinator, key, field):
        super().__init__(coordinator)
        self.key = key
        self._attr_entity_registry_enabled_default = key in FIELDS
        self._attr_name = 'Solplanet Local ' + key.replace('_', ' ').title()
        self._attr_icon = ICONS.get(key) or ("mdi:flash" if key.endswith("_v") else "mdi:current-dc" if key.endswith("_a") else None)
        self._attr_unique_id = f'{coordinator.serial}_{key}'
        self.entity_id = f'sensor.solplanet_local_{key}'
        self._attr_native_unit_of_measurement = field.unit
        self._attr_device_class = field.device_class
        self._attr_state_class = field.state_class
        info = coordinator.api.info[coordinator.serial]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.serial)},
            name='Solplanet Local',
            manufacturer='Solplanet',
            model=info.get('model'),
            serial_number=coordinator.serial,
            sw_version=(info.get('msw') or '').strip() or None,
        )

    @property
    def available(self):
        return super().available and self.coordinator.data is not None and self.coordinator.data.values.get(self.key) is not None

    @property
    def native_value(self):
        return self.coordinator.data.values[self.key]

    @property
    def extra_state_attributes(self):
        if self.key != 'falownik':
            return None
        raw = self.coordinator.data.raw
        attrs = {k: list(raw[k]) if isinstance(raw[k], list) else raw[k] for k in ATTRS}
        if self.coordinator.data.counter_holds:
            attrs['counter_guard_holds'] = dict(self.coordinator.data.counter_holds)
        if self.coordinator.data.counter_rejections:
            attrs['counter_guard_rejections'] = dict(self.coordinator.data.counter_rejections)
        return attrs


class GridSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        self.key = key
        field = METER_FIELDS[key]
        self._attr_translation_key = key
        self._attr_unique_id = f'{coordinator.serial}_{key}'
        self.entity_id = f'sensor.solplanet_local_{key}'
        self._attr_native_unit_of_measurement = field.unit
        self._attr_device_class = field.device_class
        self._attr_state_class = field.state_class
        self._attr_entity_registry_enabled_default = not key.endswith('_today')
        # Meter has no independent serial in the verified response.
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.serial)},
        )

    @property
    def available(self):
        return super().available and self.coordinator.data is not None and self.coordinator.data.values.get(self.key) is not None

    @property
    def native_value(self):
        data = self.coordinator.data
        return data.values[self.key] if data is not None else None
