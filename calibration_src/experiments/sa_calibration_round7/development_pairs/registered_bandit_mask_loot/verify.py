"""Recheck the original room's reward order, physical choices, item settlement and RNG states."""
import gzip
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native.offscreen_probe import RETAIL
from ..bowl_doll_followups import paired as loot
from ..combined_hand_and_sear.campaign import run_job
from . import edition,session,source,original
def branch(label,case,job,route):
    path=source.HERE/f'RETAIL_{label}.json';native=source.campaign.read(path)
    assert native['source']==RETAIL and native['physical_start']==case['packet'] and native['plan']==original.PLANS[label]
    assert native['fixture_sources']['MaskedReward.java']==source.campaign.sha(source.HERE/'MaskedReward.java')
    assert native['peer']==source.campaign.sha(source.HERE/'peer.py') and native['source_capture']==source.campaign.sha(source.HERE/'SOURCE.json')
    assert native['event'][0]['cmd']=='choose 1' and native['event'][1]['enemies']==['BanditChild','BanditLeader','BanditBear']
    for k,w in case['after'].items():
        a=native['generated'][k];assert (list(map(int,a)) if isinstance(w,list) else a)==w,(label,k,w,a)
    e,s,f=source.replay(edition,job,route['actions'])
    assert isinstance(e._inner.delegate._reward,session.Reward)
    raw=e._raw;actual=[[b['slot'],b['sim_action'],b['source_ref']['base_offset']] for b in raw.choice_metadata['choices']]
    assert actual==[[j,81+j,322+6*j] for j in range(7)]
    assert all(tuple(raw.raw_base[322+6*j:328+6*j])==tuple(x) for j,x in enumerate(case['rows']))
    rows=native['rows'];errors={v['at']:v['error'] for v in native['errors']};actions=[]
    assert set(errors)=={j for j,v in enumerate(native['plan']) if v.startswith('try')}
    assert [r['reward_type'] for r in rows[0]['rewards']]==['GOLD','RELIC','POTION','CARD']
    initial_deck=rows[0]['deck']
    for j,r in enumerate(rows):
        model=loot.model(e,f);retail=loot.retail(r);loot.compare(model,retail)
        if j:
            prior=rows[j-1];deck=prior['deck'];assert r['deck'][:len(deck)]==deck
            born=prior['cards'][int(prior['cmd'].split()[1])] if prior.get('label','').startswith('take') else None
            assert r['deck'][len(deck):]==([born] if born else [])
        if j==len(native['plan']):break
        op=r['cmd'].split();a=None
        if op[0]=='choose':a=model['controls'][int(op[1])]
        elif op==['proceed']:a=171
        elif op==['skip']:a=177
        elif op[:2]==['potion','discard']:a=105+int(op[2])
        elif op[:2]==['potion','use']:assert 70+int(op[2]) not in model['controls'] and not f.supported_actions[70+int(op[2])] and 'cannot be used' in errors[j]
        else:raise ValueError(op)
        if a is not None:
            prior=f;f=source.step(s,f,a)
            assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(prior,a,f)
        actions.append(dict(original=r['cmd'],action=a,model=model))
    if label=='pass':
        assert rows[-1]['deck']==initial_deck and rows[-1]['relics']==rows[0]['relics'] and rows[-1]['gold']==rows[0]['gold'] and rows[-1]['belt']==rows[0]['belt']
    return dict(branch=label,frames=len(rows),source=source.campaign.sha(path),before_assets=loot.retail(rows[0]),commands=actions,after_assets=loot.retail(rows[-1]))
def run():
    h=source.HERE;c=source.campaign.read(h/'SOURCE.json');job,route=source.read()
    samples=[branch(name,c,job,route) for name in original.PLANS]
    _,blob=run_job(job,edition.__name__,2000);r=json.loads(blob);assert r['determinism']['matched'] and r['actions'][:len(route['actions'])]==route['actions'] and len(r['actions'])>len(route['actions'])
    p=h/'NATURAL.json.gz';p.write_bytes(gzip.compress(blob.encode() if isinstance(blob,str) else blob,mtime=0))
    report=dict(signature=edition.interface_signature().state_sha256,branches=samples,original_frames=sum(v['frames'] for v in samples),
        natural=dict(seed=r['seed'],floor=r['engine_floor'],actions=len(r['actions']),reason=r['reason'],cause=r['cause'],partial=r['incomplete_action_sets'],repeat=r['determinism'],route=source.campaign.sha(p)))
    source.campaign.write(h/'RESULTS.json',report);print(report['original_frames'],report['natural'],flush=True)
if __name__=='__main__':run()
