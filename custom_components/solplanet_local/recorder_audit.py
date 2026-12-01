"""Pure read-only checks for reference Recorder migration; no HA imports."""
EXPECTED = {'sensor.falownik_suma': ('kWh', 'energy', True, False),
            'sensor.falownik_moc': ('kW', 'power', False, True)}


def assess_recorder(metadata, statistics, dev_ids):
    if not isinstance(metadata, list) or not isinstance(statistics, dict):
        raise ValueError('Unexpected Recorder response')
    by_id = {m['statistic_id']: m for m in metadata}
    issues = []
    for eid, expected in EXPECTED.items():
        m = by_id.get(eid, {})
        actual = tuple(m.get(k) for k in ('statistics_unit_of_measurement', 'unit_class', 'has_sum', 'has_mean'))
        if actual != expected or m.get('source') != 'recorder':
            issues.append(f'{eid}: missing or incompatible statistic metadata')
        if not statistics.get(eid):
            issues.append(f'{eid}: no recent statistics returned')
    for eid in sorted(set(dev_ids) & set(by_id)):
        issues.append(f'DEV statistic exists: {eid}')
    return {'metadata_ok': not issues, 'issues': issues, 'metadata': metadata,
            'statistics': statistics, 'apply_supported': False,
            'scope': 'Recent statistics and metadata only; not proof of handover or historical integrity'}
