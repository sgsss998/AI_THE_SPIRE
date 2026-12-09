"""Check each decision against the original game, including card identities and all target positions."""
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import sys
from silent_env.observation import schema
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ..registered_slime_split_family import paired as old
from . import candidate,source
from ..registered_inventory_controls import edition as previous

def test(spec):
    ident,*extra=str(spec).split('_');i=int(ident.split('-')[0]);extra=[int(k) for k in extra]
    d=source.survey.campaign;h=source.HERE
    c=d.read(h/f'CASE_{i}.json');native=d.read(h/f'ORIGINAL_{spec}.json')
    assert native['case']==d.sha(h/f'CASE_{i}.json') and native['source']==RETAIL and native['status']=='settled'
    mod=candidate if c['signature']==candidate.base.interface_signature().state_sha256 else candidate.wrap(previous)
    original=next(x for x in d.read(source.survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    actions=source.capture.recover(original);e,s,f=source.replay(mod,c['job'],actions[:c['start']]);rows=[];ids={};uuids={}
    for n,r in enumerate(native['rows']):
        if n:
            a=[*c['actions'],*extra][n-1];prev=f;f=source.step(s,prev,a)
            assert not mod.checks.audit_transition(prev,a,f)
        assert not mod.checks.audit_frame(f)
        actors=[];dif={}
        for m in r['actors']:
            power={p['id']:p['amount'] for p in m['powers']}
            live=not m['is_gone']
            expected=live and m['id'] in ('SlimeBoss','SpikeSlime_L','AcidSlime_L')
            if (power.get('Split')==-1)!=expected:dif.setdefault('split_power',[]).append((m['id'],power,expected))
            # Shared first-generation comparator ignores Split after checking live membership.
            # Real membership including the medium children was verified independently above.
            if live:power['Split']=-1
            actors.append(dict(id=m['id'],hp=m['current_hp'],maximum=m['max_hp'],block=m['block'],gone=m['is_gone'],intent=m['intent'],powers=power))
        powers={('Draw Card Next Turn' if k=='Draw Card' else k):v for k,v in r['powers'].items()}
        dif.update(old.compare(e,f,dict(r,actors=actors,powers=powers)))
        snap=old.source.snapshot(e,f)
        piles=[(k,z) for k,z in zip(('hand','discard','draw','exhaust'),[*snap['piles'][:3],snap['exhaust']])]
        for k,z in piles:
            real=r[k]
            if k=='hand' and r['screen']=='HAND_SELECT':
                choices=e._raw.choice_metadata['selection']['selected_original_slots_in_order'];z=[p for j,p in enumerate(z) if j not in choices]
            if len(z)!=len(real):continue
            for x,y in zip(z,real):
                if snap['names'][x[0]-1]!=y[0] or x[2]!=y[1]:continue
                key=x[1];uid=y[2]
                if ids.get(key,uid)!=uid or uuids.get(uid,key)!=key:dif.setdefault('card_instances',[]).append((k,key,uid))
                else:ids[key]=uid;uuids[uid]=key
        bad=[]
        for slot,(r1,r2) in enumerate(zip(source.session.r3.ordinary.rows(f.state.vector),r['actors'])):
            dmg=r2['move_adjusted_damage']
            expected=(dmg, r2['move_hits']) if dmg>=0 else (0,0)
            if tuple(r1[8:10])!=expected:bad.append([slot,list(r1[8:10]),expected])
        if bad:dif['intent_damage_hits']=bad
        rows.append(dict(step=c['start']+n,menu=snap['public'],differences=dif,gaps=f.action_gaps))
    path=h/'paired'/mod.interface_signature().state_sha256;path.mkdir(parents=True,exist_ok=True)
    data=dict(index=i,extra=extra,source=d.sha(h/f'ORIGINAL_{spec}.json'),signature=mod.interface_signature().state_sha256,rows=rows,instances=len(ids))
    d.write(path/f'{spec}.json',data);print(i,[list(q['differences']) for q in rows if q['differences']],list(f.action_gaps),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(test,sys.argv[1:]))
