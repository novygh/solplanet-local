"""Read-only reference-profile migration proposal. No production apply."""
from .preflight import assess
from .protocol import FIELDS

RECORDED = ('sensor.falownik_moc', 'sensor.falownik_suma')
DEPENDENT = ('sensor.suma_produkcji', 'sensor.oddano_do_sieci')


def plan(registry, states, entry, statistic_ids=None, *, recorder=None):
    mapping = assess(registry, states, entry)
    blockers = []
    if not mapping['mapping_ok']:
        blockers.append('Entity mapping failed')
    if recorder is not None:
        if not recorder.get('metadata_ok'):
            blockers.append('Recorder metadata or recent statistics audit failed')
        statistic_ids = [m['statistic_id'] for m in recorder.get('metadata', [])]
    if statistic_ids is None:
        blockers.append('Recorder statistic metadata not verified')
    else:
        ids = set(statistic_ids)
        for eid in RECORDED:
            if eid not in ids:
                blockers.append('Production statistic is absent: ' + eid)
        for key in FIELDS:
            if 'sensor.solplanet_local_' + key in ids:
                blockers.append('DEV statistic exists: sensor.solplanet_local_' + key)
    # Separate from registry preflight; no assumptions about arbitrary YAML.
    blockers += ['Dependent energy template availability guards not verified',
                 'Isolated HA Recorder handover and rollback not proven',
                 'Production apply deliberately disabled']
    return {'mapping': mapping, 'profile': 'reference_rest',
            'recorder_preserve_ids': list(RECORDED),
            'dependent_templates_preserve_ids': list(DEPENDENT),
            'blockers': blockers, 'apply_supported': False,
            'recorder_audit': None if recorder is None else {'metadata_ok': recorder.get('metadata_ok'), 'issues': recorder.get('issues', []), 'scope': recorder.get('scope')},
            'steps': ['Verify fresh backup and historical statistics',
                      'Guard dependent templates against unavailable sources',
                      'Remove only reference REST and ten replaced templates in staged configuration',
                      'Release legacy template registry ownership without renaming historical IDs',
                      'Assign production IDs using tested HA registry lifecycle, not direct database writes',
                      'Verify states, history, statistic metadata and first new increments',
                      'Restore original configuration and ownership on failed verification']}
