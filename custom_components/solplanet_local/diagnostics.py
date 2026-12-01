"""Read-only diagnostic report; no network requests or extra entities."""
from .protocol import ATTRS


def _text(info, key):
    value = info.get(key)
    return value.strip() or None if isinstance(value, str) else None


def _source(api, coordinator, *, meter=False):
    prefix = 'meter_' if meter else ''
    counts = {k: v for k, v in api.request_counts.items()
              if k.startswith('meter_' if meter else 'inverter_')}
    previous = getattr(api, prefix + 'previous')
    last_success = getattr(api, prefix + 'last_success')
    guard = getattr(api, 'meter_guard' if meter else 'inverter_guard', None)
    return {
        'consecutive_failures': getattr(coordinator, 'failures', None),
        'counter_guard_loaded': guard.loaded if guard else None,
        'counter_guard_writes_since_setup': guard.writes if guard else None,
        'counter_guard_rated_w': guard.rated_w if guard else None,
        'positive_jump_check': bool(guard and guard.rated_w ),
        'poll_interval_seconds': coordinator.update_interval.total_seconds() if coordinator else None,
        'last_update_success': coordinator.last_update_success if coordinator else None,
        'http_requests_since_setup': sum(counts.values()),
        'http_requests_by_endpoint': counts,
        'errors_since_setup': api.meter_errors if meter else api.errors - api.meter_errors,
        'last_latency_ms': getattr(api, prefix + 'last_latency_ms'),
        'last_success': last_success.isoformat() if last_success else None,
        'last_device_time': previous.raw['tim'] if previous else None,
        'last_valid_raw': {k: previous.raw[k] for k in (('tim','flg','pac','iet','oet','itd','otd') if meter else ATTRS)} if previous else None,
        'counter_guard_rejections': dict(getattr(previous, 'counter_rejections', {})),
        'counter_guard_holds': dict(getattr(previous, 'counter_holds', {})),
        'last_valid_values': dict(previous.values) if previous else None,
    }


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    api = coordinator.api
    info = api.info.get(coordinator.serial, {}) if api.info else {}
    firmware = {key: _text(info, key) for key in ('msw','ssw','tsw','cmv','Isw')}
    return {
        'schema_version': 9,
        'options': coordinator.settings.as_dict() if hasattr(coordinator, 'settings') else None,
        'mode': 'production',
        'counter_scope': 'current runtime; attempts include discovery; expected meter discovery 404 is not an error; config-flow requests excluded',
        'http_requests_since_setup': api.requests,
        'errors_since_setup': api.errors,
        'recent_errors': list(api.recent_errors),
        'recent_counter_anomalies': list(api.recent_counter_anomalies),
        'device_info': {
            'model': _text(info, 'model'),
            'rate': info.get('rate') if type(info.get('rate')) is int else None,
            'mty': info.get('mty') if type(info.get('mty')) is int else None,
        },
        'firmware': {
            'inverter_reported_fields': firmware,
            'dongle_version': None,
            'dongle_version_status': 'not_verified',
        },
        'observed_capabilities': {
            'ac_voltage_channels': len(api.previous.raw['vac']),
            'ac_current_channels': len(api.previous.raw['iac']),
            'pv_voltage_channels': len(api.previous.raw['vpv']),
            'pv_current_channels': len(api.previous.raw['ipv']),
        } if api.previous else None,
        'inverter': {**_source(api, coordinator), 'poll_reason': getattr(coordinator, 'poll_reason', None)},
        'meter': {'discovery_status': api.meter_status, **_source(api, coordinator.meter, meter=True)},
    }
