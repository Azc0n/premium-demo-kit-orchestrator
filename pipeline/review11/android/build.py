"""Master the Android Review 11 shots from archived AVD recordings."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R10 = ROOT / 'pipeline/review10/android'
sys.path.insert(0, str(R10))
import render

CLIPS = ('more_upload', 'translations', 'effects', 'pm_noforwards')
OUT = ROOT / '.local/create11/final/Android'
SCRATCH = ROOT / '.local/create11/android'


previous = render.install_passes


def install():
    previous()
    grade = render.replay.grade
    original = grade.adjust

    def adjust(edit, i, frame):
        result = original(edit, i, frame)
        if edit.key == 'more_upload':
            from window11 import blue, composer
            blue(result, i)
            composer(edit, i, result)
        elif edit.key == 'translations':
            from window11 import channel
            channel(edit, i, result)
        return result
    grade.adjust = adjust
    import r8glass, r8translate, r8pm
    from window11 import clear
    r8glass.status = r8translate.status = r8pm.status = clear


if __name__ == '__main__':
    render.CLIPS, render.SCRATCH, render.OUT = CLIPS, SCRATCH, OUT
    render.install_passes = install
    render.main()
