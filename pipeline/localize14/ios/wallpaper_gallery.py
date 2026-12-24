"""Install the wallpaper story's camera roll on its recording simulator."""
import hashlib
from pathlib import Path
import subprocess
import time


def gallery():
    # The shared review set has the red flowers and tower from the final
    # iOS story. The earlier clips/ directory has a different photo at 05.
    folder = Path(__file__).resolve().parents[2] / 'review5-android/clips/wallpapers/assets/gallery'
    photos = sorted(folder.glob('*.jpg'))
    if ([f.name[:2] for f in photos] != [f'{i:02}' for i in range(1, 13)]
            or photos[4].name != '05-eiffel.jpg'):
        raise ValueError('Expected the twelve wallpaper photos with Paris in the middle of row two')
    return photos


def remaining(dcim, photos):
    """Match original bytes, not a local stamp that could survive a simulator reset."""
    # simctl renames each import IMG_#### in increasing DCIM order. Read
    # only candidates of the right size, and never edit the library itself.
    sizes = {p.stat().st_size for p in photos}
    wanted = {hashlib.sha256(p.read_bytes()).digest(): p for p in photos}
    files = sorted(p for p in dcim.glob('*/*') if p.is_file() and p.name.startswith('IMG_'))
    last = files[-len(photos):]
    order = [wanted.get(hashlib.sha256(p.read_bytes()).digest()) if p.stat().st_size in sizes else None
             for p in last]
    # Photos shows the newest import first. Resume a partially seeded
    # library, including one interrupted between two addmedia commands.
    for n in range(len(order), 0, -1):
        if order[-n:] == photos[-n:][::-1]:
            return photos[:-n][::-1]
    return photos[::-1]


def ensure_gallery(udid):
    resources = subprocess.check_output(
        ['xcrun', 'simctl', 'getenv', udid, 'SIMULATOR_SHARED_RESOURCES_DIRECTORY'], text=True).strip()
    if not resources or not Path(resources).is_absolute():
        raise ValueError('Cannot locate the recording simulator media directory')
    dcim = Path(resources) / 'Media/DCIM'
    photos = gallery()
    pending = remaining(dcim, photos)
    for path in pending:
        subprocess.run(['xcrun', 'simctl', 'addmedia', udid, str(path)], check=True)
        time.sleep(1)  # Distinct dates for the native Recents sort.
    if pending and remaining(dcim, photos):
        raise ValueError('Could not verify the wallpaper gallery in the simulator')
    print(f'Wallpaper gallery: imported {len(pending)}, checked {len(photos)} photos', flush=True)


def tower_score(rgb):
    """Match the actual gallery tile before the touch marker obscures it."""
    import cv2 as cv
    photo = cv.imread(str(gallery()[4]), cv.IMREAD_GRAYSCALE)
    h, w = photo.shape
    side = min(h, w)
    y, x = (h - side) // 2, (w - side) // 2
    square = photo[y:y+side, x:x+side]
    tile = cv.resize(square, (120, 120), interpolation=cv.INTER_AREA)[10:-10, 10:-10]
    image = cv.resize(cv.cvtColor(rgb, cv.COLOR_RGB2GRAY), (360, 540), interpolation=cv.INTER_AREA)
    return float(cv.matchTemplate(image[209:398, 100:260], tile, cv.TM_CCOEFF_NORMED).max())
