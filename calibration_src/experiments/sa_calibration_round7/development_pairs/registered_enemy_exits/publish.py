"""Pin the 30 input recordings, original combat, tested rules and repeated registered outputs."""
from . import source,core_entry,edition,routes
from .original import FOLLOW
import gzip,json
def run():
    h=source.HERE;c=source.campaign
    sig=edition.interface_signature().state_sha256
    next_stops=[]
    for i in routes.TARGETS:
        route=c.read(h/'routes'/f'{i}.json');pair=c.read(h/'paired'/f'{i}.json')
        assert route['signature']==pair['signature']==sig and route['continued']
        if route['reason']=='unsupported':
            d=json.loads(gzip.decompress((h/'routes'/f'{i}.json.gz').read_bytes()))['stop']
            next_stops.append(dict(index=i,step=route['actions'],floor=route['floor'],action=d['action'],before=d['before']['scene'],after=d['after']['scene'],
                before_objects=source.public(d['before']),after_objects=source.public(d['after']),remaining=route['cause']))
    c.write(h/'NEXT_STOPS.json',next_stops)
    dep=[source.recheck.HERE/'RECHECK.json',source.recheck.HERE/'recheck.py',h.parent/'event_deck_selection'/'live.py',
         h.parent/'act_two_registered_grids'/'paired.py',h.parent/'gremlin_thieves'/'probe.py',h.parent/'combined_hand_and_sear'/'campaign.py',
         h.parent/'following_combat'/'capture.py',h.parent/'following_combat'/'session.py',h.parent/'fixed_hand_bottles'/'session.py',
         c.HERE/'death_family'/'session.py',c.HERE/'death_family'/'thief_rewards'/'observation'/'build.py',
         c.HERE/'ordinary_pairs'/'horn.py',h.parent/'bowl_doll_followups'/'paired.py',c.HERE/'shop_range'/'audit.py']
    parent=source.parent.interface_signature().state_sha256
    for i,(_,_,row) in source.register().items():
        file=source.recheck.HERE/'routes'/parent/('%04d.json.gz'%i)
        assert c.sha(file)==row['trace']
        dep.append(file)
    for f in h.glob('RETAIL_*.json'):
        d=c.read(f)
        assert d['peer']==c.sha(h/('prior_peer.py' if any(not m['hp'] for m in d['inputs']['actors']) else 'native_peer.py')) and all(v==c.sha(h/k) for k,v in d['fixture_sources'].items()) and 'CurlRoom.java' in d['fixture_sources']
    for f in h.glob('FADED_*.json'):
        d=c.read(f)
        assert d['peer']==c.sha(h/('prior_peer.py' if 'PriorCasualty.java' in d['fixture_sources'] else 'fade_peer.py')) and d['source_fast']==c.sha(h/f.name.replace('FADED_','RETAIL_'))
    files={f.relative_to(h).as_posix():c.sha(f) for f in sorted(h.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.name!='FILES.json'}
    dependencies={f.relative_to(c.HERE).as_posix():c.sha(f) for f in sorted(set(dep))}
    c.write(h/'FILES.json',dict(parent=parent,core=core_entry.interface_signature().state_sha256,signature=sig,geometry=[3652,224],core_geometry=[3430,224],
        interface=core_entry.__name__+'.wrap',files=files,dependencies=dependencies))
    check=c.read(h/'FILES.json')
    assert all(c.sha(h/k)==v for k,v in check['files'].items()) and all(c.sha(c.HERE/k)==v for k,v in check['dependencies'].items())
    print(len(files),len(dependencies),sig,c.sha(h/'FILES.json'),flush=True)
if __name__=='__main__':run()
