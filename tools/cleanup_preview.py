"""List only known project artifacts. No deletion, no recursive globbing."""
from pathlib import Path
import re

ARCHIVE = re.compile(r'solplanet-local-0\.[1-9]\.\d+(?:-dev)?\.zip\Z')
DIRECTORY = re.compile(r'solplanet-local-0\.[1-9]\.\d+(?:-dev)?\Z')

def inventory(root):
    result = []
    for p in sorted(root.iterdir()):
        if p.is_symlink():
            continue
        if p.is_file() and (ARCHIVE.fullmatch(p.name) or p.name in {'solplanet_audit.txt', 'solplanet_api_audit.txt'}):
            result.append(str(p))
    staging = root / 'solplanet-dev'
    if staging.is_dir() and not staging.is_symlink():
        for p in sorted(staging.iterdir()):
            if p.is_dir() and not p.is_symlink() and DIRECTORY.fullmatch(p.name):
                result.append(str(p))
    return result

if __name__ == '__main__':
    root = next((p for p in (Path('/homeassistant'), Path('/config')) if (p / '.storage/core.entity_registry').is_file()), None)
    if root is None:
        raise SystemExit('STOP: configuration not found')
    print('=== CLEANUP PREVIEW — NOT DELETING ===')
    for path in inventory(root):
        print(path)
    print('Protected: backups, installed integration, .storage, YAML, Recorder, unknown files.')
    print('No deletion implemented; review after production migration and backup verification.')
