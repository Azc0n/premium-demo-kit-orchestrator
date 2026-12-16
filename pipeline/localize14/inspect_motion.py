"""Record a manual finding for a specific pair after watching both clips."""
import argparse
import json
import time
import fcntl
import release15 as review
import provenance

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('key',help='lang/platform/scene, e.g. ru/iOS/quick_replies')
    cli.add_argument('--confirmed',nargs=2,metavar=('CLIP_SHA256','EN_SHA256'))
    cli.add_argument('--reason',help='Frame interval and reason for the observed difference')
    args=cli.parse_args()
    job=tuple(args.key.split('/'))
    if job not in review.JOBS:cli.error('Unknown job')
    _,p,name=job
    comparison=('en',p,name)
    current=[]
    refs=provenance.load()
    for j in (job,comparison):
        manifest=review.read(review.receipt(*j))
        path=review.target(*j)
        src=review.source(*j)
        grade=review.read(src.with_suffix('.json'))
        provenance.validate(j,grade,refs)
        key=review.digest(path)
        if (review.digest(src)!=manifest['input'] or grade['output']!=manifest['input']
            or review.digest(review.master(*j))!=grade['source'] or manifest['sha256']!=key):
            cli.error('The simulator take changed, repeat the review.')
        print(key,path)
        current.append(key)
    score=review.read(review.WORK/'qc/all.json')[args.key]
    if score['key']!=current:cli.error('Motion scan is stale')
    held=review.read(review.STATE/'report.json',{}).get('held',{}).get(args.key,{})
    flags=review.read(review.STATE/'review/summary.json',{}).get('flagged',{}).get(args.key,{})
    if not held.get('reasons') and not flags.get('checks'):cli.error('No motion flags')
    print(json.dumps([held,flags],ensure_ascii=False))
    if not args.confirmed:return
    if current!=args.confirmed:cli.error('Pair changed')
    if not args.reason or len(args.reason.strip())<28:cli.error('Provide a frame interval and explanation')
    with (review.STATE/'spot-checks.jsonl').open('a') as log:
        fcntl.flock(log,fcntl.LOCK_EX)
        path=review.STATE/'inspected.json'
        entries=review.read(path,{})
        entries[args.key]=current[0]
        log.write(json.dumps(dict(key=args.key,sha256=current[0],reference=current[1],
                                  at=time.strftime('%F %T'),reason=args.reason),ensure_ascii=False)+'\n')
        log.flush()
        review.write(path,entries)
if __name__=='__main__':main()
