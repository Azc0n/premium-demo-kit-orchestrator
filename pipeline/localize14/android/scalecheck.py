"""Audit the shared Android capture scales against verified take logs."""
import argparse
import hashlib
import math

from stage import LANGS, NAMES, WORK, PIPE, read, save, profiles

CATALOG=PIPE/'localize14/bootstrap/scenes.json'


def scales(row,code):
    base=row['android_scale_by_language'].get(code,row['android_scale'])
    caps=row.get('android_scale_by_part',{})
    parts={}
    for variant in profiles(row['id']):
        override=caps.get(variant,{})
        parts[variant or 'main']=max(base,override.get(code,override.get('*',0.)))
    return parts


def normalized(n):
    if not math.isfinite(n) or not 1.<=n<=30.:
        raise ValueError(('Unexpected live clock',n))
    return round(float(n),6)


def scan():
    manifest=read(WORK/'inputs.json')
    clocks={}
    for code in ['en',*LANGS]:
        for key in NAMES:
            ref='/'.join((code,'Android',key))
            item=manifest['shots'][ref]
            if item.get('state')!='current':continue
            folder=WORK/'takes'/code/key
            proof=folder/'out/master.json'
            if not proof.exists() or read(proof).get('sha256')!=item['master']:continue
            if not (WORK/'masters'/code/(key+'.mp4')).is_file():continue
            parts={}
            for variant,profile in profiles(key).items():
                native=folder/'out'/(key+'.android.en'+variant+'.take.json')
                actual=read(native)['timeScale']
                clock=read(folder/profile)['capture']['timeScale']
                if not math.isclose(actual,clock,abs_tol=1e-6):
                    # A retained half has its own capture log. The new
                    # profile also describes the newly recorded half.
                    prior=folder/'out'/('prior-'+variant+'.json')
                    if not prior.exists() or read(prior)['variant']!=variant:
                        raise ValueError((ref,variant,clock,actual))
                parts[variant or 'main']=normalized(actual)
            clocks[ref]=parts
    return clocks


def proposed(file,clocks):
    for show in file['shows']:
        key=show['id']
        codes=show['android_scale_by_language']
        variants=show.setdefault('android_scale_by_part',{})
        if key=='last_seen':
            variants.setdefault('B',{})['*']=9.
        for code in file['languages']:
            actual=clocks.get('/'.join((code,'Android',key)))
            if not actual:continue
            # Select the minimum common clock. A separately recorded
            # half of a split scene may have used more oversampling.
            shared=min(actual.values())
            if math.isclose(shared,show['android_scale']):codes.pop(code,None)
            else:codes[code]=shared
            for part,value in actual.items():
                overrides=variants.setdefault(part,{})
                target=max(shared,overrides.get('*',0.))
                if math.isclose(target,value):overrides.pop(code,None)
                else:overrides[code]=value
                if not overrides:variants.pop(part,None)
        if not variants:show.pop('android_scale_by_part')
        show['android_scale_by_language']={k:codes[k] for k in file['languages'] if k in codes}
    return file


def differences(file,clocks):
    result={}
    for row in file['shows']:
        for code in file['languages']:
            ref='/'.join((code,'Android',row['id']))
            if ref not in clocks:continue
            expected=scales(row,code)
            if clocks[ref]!=expected:result[ref]={'take':clocks[ref],'catalog':expected}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--update',action='store_true',help='Write only measured scale differences to the shared catalog')
    p.add_argument('--require-all',action='store_true')
    args=p.parse_args()
    original=CATALOG.read_bytes()
    file=read(CATALOG)
    clocks=scan()
    capacity=len(file['languages'])*len(file['shows'])
    delta=differences(file,clocks)
    print('Verified master clocks',len(clocks),'of',capacity,'differences',len(delta))
    if args.require_all and len(clocks)!=capacity:raise SystemExit('Some native takes are still pending')
    if args.update and delta:
        fresh=proposed(file,clocks)
        delta=differences(fresh,clocks)
        if delta:raise RuntimeError(delta)
        if original!=CATALOG.read_bytes():raise RuntimeError('Catalog changed during scan. Please rerun.')
        save(CATALOG,fresh)
        print('Updated the scale map for verified native takes.')
    save(WORK/'scalecheck.json',dict(verified=len(clocks),capacity=capacity,clocks=clocks,
        catalog=hashlib.sha256(CATALOG.read_bytes()).hexdigest(),differences=delta))
    if delta:raise SystemExit('Capture clocks differ from the shared catalog')

if __name__=='__main__':main()
