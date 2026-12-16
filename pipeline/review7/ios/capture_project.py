"""Prepare a private capture tree with the approved Review 7 iOS scripts."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import prepare


def apply(project):
    directory = project/'pipeline/review5-ios'
    index = json.loads((directory/'takes.json').read_text())
    changes = json.loads((HERE/'changes.json').read_text().replace('{project}', str(project)))
    for scene, files in changes.items():
        folder = directory/index[scene]['dir']
        for name, edits in files.items():
            data = json.loads((folder/name).read_text())
            for path, value in edits:
                target = data
                for item in path[:-1]:
                    target = target[item]
                target[path[-1]] = value
            (folder/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    article = project/'pipeline/clips/rich_formatting/article.md'
    dubai = article.read_text().split('\n---')[0].strip()
    dubai = dubai.replace('assets/photos/dubai-skyline.jpg', 'assets/review/dubai.jpg')
    (directory/index['rich_formatting']['dir']/'article-review.md').write_text(dubai+'\n')
    return list(changes)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dest', type=Path, default=ROOT/'.local/capture-review7-ios')
    args = p.parse_args()
    project = prepare.expand(args.dest.expanduser().resolve(), current=True)
    scenes = apply(project)
    prepare.verify(project)
    print(len(scenes), 'take scripts ready at', project)


if __name__ == '__main__':
    main()
