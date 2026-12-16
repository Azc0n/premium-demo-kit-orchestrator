"""Run the original full-resolution tag animation without the extra header tint."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile


def animate(project, base, src):
    post = project / 'pipeline/review5-ios/post'
    take = json.loads((src / 'folder_tags.android.en.take.json').read_text())
    geo = next(j['folderTags'] for j in take['lines'] if j.get('tag') == 't0' and 'folderTags' in j)
    recorded = json.loads((post / 'folds/geo1.json').read_text())
    for field in ('tabs', 'pills'):
        assert [a['px'] for a in geo[field]] == [a['px'] for a in recorded[field]]

    target = base / 'folder_tags.mov'
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        d = Path(tmp) / 'folds'
        shutil.copytree(post / 'folds', d)
        (d / 'geo1.json').write_text(json.dumps(geo))
        renderer = d / 'render.py'
        code = renderer.read_text()
        # Suppress only the colour wash. Keep the pulse confined to the
        # original glyph mattes and the cake animation from the live header.
        start = code.index('    if ix:\n        # The light navigation surface')
        end = code.index('    for high,low,L,R,slab,cells in groups:', start)
        code = code[:start] + code[end:]
        old = 'frame=raw[t].copy()\n        k=min(1.,max(.29,ks[t]))'
        assert old in code
        renderer.write_text(code.replace(old, '''frame=cv.addWeighted(neutral,k,bg,1-k,0.)
        frame[:156]=raw[t,:156]
        frame[156:300,270:440]=raw[t,156:300,270:440]''').replace(
            '-.01,-.025,-.019,-.009,-.002', '.018,.004,-.004,-.006,-.003'))
        config = d / 'folders.py'
        config.write_text(config.read_text().replace('A=BASE/"android4/raw/clips/folder_tags/out"',
                                                     'A=Path(' + repr(str(src)) + ')'))
        env = dict(os.environ, PYTHONPATH=str(post), PW=str(project))

        def run(*args):
            subprocess.run([sys.executable, *map(str, args)], cwd=d, env=env, check=True)
        run('-c', (d / 'pull.py').read_text().replace('for ix in [0,1]:', 'for ix in [1]:'))
        run('render.py', 1)
        shutil.copyfile(d / 'Android/pulse.mov', target)
        return target
