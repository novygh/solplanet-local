"""Neutral dry-run for user-confirmed entity pairs; never changes HA."""
import math


def assess_pairs(pairs, registry, states, entry, metadata):
    """Require explicit semantic confirmation, ownership and exact metadata.

    Equal units/classes alone do not establish physical identity. A mismatch in
    total energy is not silently offset, converted, or treated as a reset.
    """
    active = {e['entity_id']: e for e in registry.get('entities', [])}
    deleted = {e['entity_id'] for e in registry.get('deleted_entities', [])}
    stats = {e['statistic_id']: e for e in metadata}
    if not isinstance(pairs, dict) or not pairs:
        raise ValueError('Explicit nonempty mapping required')
    rows = []
    for old, new in pairs.items():
        issues = []
        if not isinstance(old, str) or not isinstance(new, str) or not old.startswith('sensor.') or not new.startswith('sensor.'):
            raise ValueError('Only sensor entity IDs are supported')
        a, b = active.get(old, {}), active.get(new, {})
        if old == new or old in pairs.values() or list(pairs.values()).count(new) != 1:
            issues.append('Overlapping or duplicate mapping')
        if a.get('platform') == 'solplanet_local':
            issues.append('Source is already Solplanet Local')
        if b.get('platform') != 'solplanet_local' or b.get('config_entry_id') != entry.get('entry_id'):
            issues.append('Target ownership mismatch')
        if old in deleted or new in deleted:
            issues.append('Deleted registry entry requires review')
        if new in stats:
            issues.append('Target has existing statistic metadata')
        sa, sb = states.get(old, {}), states.get(new, {})
        aa, ab = sa.get('attributes', {}), sb.get('attributes', {})
        for key in ('unit_of_measurement', 'device_class', 'state_class'):
            if aa.get(key) != ab.get(key):
                issues.append(key + ' mismatch')
        if old in stats:
            m = stats[old]
            if m.get('source') != 'recorder' or m.get('statistics_unit_of_measurement') != aa.get('unit_of_measurement'):
                issues.append('Existing statistic metadata needs review')
            if aa.get('state_class') in ('total', 'total_increasing') and m.get('has_sum') is not True:
                issues.append('Existing statistic sum flag mismatch')
            if aa.get('state_class') == 'measurement' and m.get('has_mean') is not True:
                issues.append('Existing statistic mean flag mismatch')
        delta = None
        try:
            x,y = float(sa['state']), float(sb['state'])
            if not math.isfinite(x) or not math.isfinite(y):
                raise ValueError()
            delta = y-x
            if aa.get('state_class') in ('total', 'total_increasing') and not math.isclose(x,y,rel_tol=0,abs_tol=1e-8):
                issues.append('Cumulative values differ: compare simultaneous samples')
        except (KeyError,TypeError,ValueError):
            issues.append('Source or target has no finite numeric state')
        rows.append({'source': old, 'target': new, 'delta_target_minus_source': delta,
                     'source_has_statistics': old in stats, 'issues': issues})
    return {'mapping_ok': all(not r['issues'] for r in rows), 'rows':rows,
            'apply_supported':False,
            'blockers':['Physical measurement identity requires manual confirmation',
                        'Source removal and registry handover require isolated HA proof',
                        'Production apply deliberately disabled']}
