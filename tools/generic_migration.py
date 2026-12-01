"""Read-only preflight from an explicitly confirmed JSON source->target map."""
import argparse
import json
import os
import sys
from pathlib import Path
import urllib.request
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.solplanet_local.generic_migration import assess_pairs
from tools.recorder_live import fetch_audit


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mapping', type=Path, help='JSON object: existing sensor ID -> Solplanet Local sensor ID')
    args=p.parse_args()
    pairs=json.loads(args.mapping.read_text())
    if not isinstance(pairs,dict) or not pairs:
        raise ValueError('Expected nonempty JSON object')
    root=next((p for p in (Path('/homeassistant'),Path('/config')) if (p/'.storage/core.entity_registry').is_file()),None)
    if root is None: raise RuntimeError('HA configuration not found')
    registry=json.loads((root/'.storage/core.entity_registry').read_text())['data']
    entries=json.loads((root/'.storage/core.config_entries').read_text())['data']['entries']
    selected=[e for e in entries if e.get('domain')=='solplanet_local']
    if len(selected)!=1: raise RuntimeError('Expected exactly one Solplanet Local entry')
    request=urllib.request.Request('http://supervisor/core/api/states',headers={'Authorization':'Bearer '+os.environ['SUPERVISOR_TOKEN']})
    with urllib.request.urlopen(request,timeout=15) as response:
        states={s['entity_id']:s for s in json.load(response)}
    audit=fetch_audit(root,extra_ids=list(pairs))
    result=assess_pairs(pairs,registry,states,selected[0],audit['metadata'])
    print(json.dumps(result,indent=2))
    print('DRY RUN ONLY. No production apply.')
    return 0 if result['mapping_ok'] else 1

if __name__=='__main__':
    raise SystemExit(main())
