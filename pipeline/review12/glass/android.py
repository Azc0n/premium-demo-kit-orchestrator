"""Rebuild the Android cuts from archived emulator captures, before taps."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / '.local/create12/glass'
OUT = ROOT / '.local/create12/final/Android'
sys.path.insert(0, str(ROOT / 'pipeline/review11/android'))
import build
from reorder import reorder


def install():
    build.install()
    grade = build.render.replay.grade
    original = grade.adjust

    def adjust(edit, i, frame):
        result = original(edit, i, frame)
        if edit.key == 'advanced_chat_management':
            return reorder(edit, result, i, False)
        if edit.key == 'translations':
            from translation import translate
            return translate(edit, result, i)
        return result
    grade.adjust = adjust


if __name__ == '__main__':
    render = build.render
    render.CLIPS = ('advanced_chat_management', 'translations')
    render.SCRATCH, render.OUT = SCRATCH, OUT
    render.install_passes = install
    render.main()
