"""Read-only assessment of legacy and development entity ownership."""
from .protocol import FIELDS


def assess(registry, states, entry):
    active = {e['entity_id']: e for e in registry.get('entities', [])}
    deleted = {e['entity_id'] for e in registry.get('deleted_entities', [])}
    problems = []
    rows = []
    for key, field in FIELDS.items():
        old = 'sensor.' + key
        new = 'sensor.solplanet_local_' + key
        legacy = active.get(old)
        dev = active.get(new)
        issues = []
        if field.legacy_unique_id is None:
            if legacy is not None:
                issues.append('Unexpected registered legacy REST entity')
        elif not legacy or legacy.get('platform') != 'template' or legacy.get('unique_id') != field.legacy_unique_id:
            issues.append('Legacy template identity mismatch')
        if not dev or dev.get('platform') != 'solplanet_local' or dev.get('config_entry_id') != entry.get('entry_id') or dev.get('unique_id') != f"{entry.get('data', {}).get('serial')}_{key}":
            issues.append('Development identity mismatch')
        if old in deleted or new in deleted:
            issues.append('Deleted registry entry requires review')
        for entity in (old, new):
            state = states.get(entity)
            if not state or state.get('state') in ('unknown', 'unavailable', None):
                issues.append(f'{entity}: missing or unavailable')
                continue
            for meta, expected in [('unit_of_measurement', field.unit), ('device_class', field.device_class), ('state_class', field.state_class)]:
                if state.get('attributes', {}).get(meta) != expected:
                    issues.append(f'{entity}: {meta} mismatch')
        rows.append({'legacy': old, 'development': new, 'legacy_platform': legacy.get('platform') if legacy else None, 'issues': issues})
        problems.extend(issues)
    return {'mapping_ok': not problems, 'count': len(rows), 'rows': rows, 'apply_supported': False}
