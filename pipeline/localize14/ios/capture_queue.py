"""Use one simulator for a whole iOS recording run, including retakes."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys


def reserve():
    # Shared across checkouts, slots and raw workspaces. On macOS flock
    # stays held until the last copy of this file descriptor closes.
    path = Path.home() / 'Library/Caches/premium-demo-kit/ios.lock'
    parent = os.getenv('PREMIUM_IOS_LOCK_FD')
    if parent:
        if not os.path.samefile(int(parent), path):
            raise RuntimeError('Invalid inherited iOS recording lock')
        lease = os.fdopen(os.dup(int(parent)), 'a')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        lease = path.open('a')
    try:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('Waiting for the current iOS recording batch to finish…', file=sys.stderr, flush=True)
        fcntl.flock(lease, fcntl.LOCK_EX)
    return lease


def active_device(root):
    """Prefer a booted simulator registered by this project. Ignore personal devices."""
    devices = {int(p.name): p.read_text().strip() for p in (root / 'dev').glob('*')
               if p.name.isdigit() and p.is_file()}
    if not devices:
        return 1
    listing = subprocess.check_output(['xcrun', 'simctl', 'list', 'devices', 'booted', '--json'])
    active = {d['udid'] for group in json.loads(listing)['devices'].values() for d in group}
    return min((slot for slot, udid in devices.items() if udid in active), default=1)


if __name__ == '__main__':
    # render.sh keeps the original descriptor through build and installation.
    root = Path(os.getenv('IOS_DEMO_ROOT', '.local/locale14/ios'))
    with reserve():
        print(sys.argv[1] or active_device(root))
