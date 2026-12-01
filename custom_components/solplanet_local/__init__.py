"""Solplanet Local integration."""
async def async_setup_entry(hass, entry):
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    from .api import Api
    from .coordinator import Coordinator, MeterCoordinator
    from zoneinfo import ZoneInfo
    from .resilience import CounterGuard
    tz = ZoneInfo(hass.config.time_zone)
    def guard(source):
        return CounterGuard(hass.config.path('.storage', f'solplanet_local.{entry.entry_id}.{source}'),
                            source, tz, hass.async_add_executor_job, isolate=True)
    api = Api(entry.data['host'], async_get_clientsession(hass),
              inverter_guard=guard('inverter'), meter_guard=guard('meter'))
    coordinator = Coordinator(hass, entry, api)
    api.meter_guard.rated_w = coordinator.settings.meter_max_power_w or None
    await coordinator.async_config_entry_first_refresh()
    if not coordinator.settings.meter_enabled:
        api.meter_status = "disabled_by_options"
    elif await api.probe_meter():
        coordinator.meter = MeterCoordinator(hass, entry, api)
        # An initial meter failure must not prevent the inverter from loading.
        await coordinator.meter.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, ['sensor'])
    return True

async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, ['sensor'])
