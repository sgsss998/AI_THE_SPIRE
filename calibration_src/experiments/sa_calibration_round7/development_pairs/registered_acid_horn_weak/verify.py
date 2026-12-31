"""Check ordinary and upgraded Neutralize on a surviving acid slime and audit the original route."""
import gzip,json
from pathlib import Path
from types import SimpleNamespace
from . import edition,live,natural
from ..registered_acid_horn_followup import source
from ..registered_match_recording.recover import native

def original(n,step,upgrade):
    folder=source.previous.harness.base.old.previous.shared.files.HERE/'background_native/development'/f'random{n:02}'/'recording'
    rows=native.rows(folder/'ACTIONS.jsonl');r=rows[step-1];assert r['index']==step
    b,z=[r[k]['raw']['game_state'] for k in ('before','after')]
    assert b['seed']==z['seed'] and native.read(folder/'AUTOSAVE_SEED.json')['seed_set'] is False
    launch=native.read(folder/'START_INPUT.json')
    assert launch['seed_argument'] is None and launch['original_game']=='880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b'
    packets=native.rows(folder/'packets.jsonl')
    observer,=folder.glob('native_oracle/*/native_oracle.jsonl')
    native.bind_native([r],{(p['session'],p['sequence']):p for p in packets},[observer],launch['launch_id'])
    op,hand,slot=r['command'].split();j=int(slot);combat=b['combat_state'];card=combat['hand'][int(hand)-1]
    assert op=='play' and (card['id'],card['upgrades'])==('Neutralize',upgrade)
    before=combat['monsters'];after=z['combat_state']['monsters']
    assert len(before)==len(after)==2 and before[1-j]['current_hp']==after[1-j]['current_hp']==0
    old=before[j];new=after[j]
    assert old['id']==new['id']=='AcidSlime_M' and new['current_hp']>0 and old['current_hp']-new['current_hp']==3+upgrade
    assert not old['powers'] and [(p['id'],p['amount']) for p in new['powers']]==[('Weakened',1+upgrade)]
    return dict(number=n,index=step,upgrades=upgrade,uid=card['uuid'],actual_target=slot,seed=b['seed'],
                hp=[old['current_hp'],new['current_hp']],weak=1+upgrade,
                journal=native.digest(folder/'ACTIONS.jsonl'),before=r['before']['raw_hash'],after=r['after']['raw_hash'])

def run():
    rows=[original(1,84,0),original(31,52,1)]
    data=natural.data();inputs=data['row']['actions'];job=data['identity']['job']
    e,s,f=source.replay(edition,job,inputs[:-1]);pre=source.horn.family.r3.ordinary.observer().inspect(e._source._env)
    end=source.step(s,f,inputs[-1]);after=source.horn.family.r3.ordinary.observer().inspect(e._source._env)
    assert pre['physical_order']==after['physical_order']==[0,-1,1] and inputs[-1]==11
    assert pre['rows'][0]['hp']==12 and after['rows'][0]['hp']==8 and after['rows'][0]['powers']=={'WEAK':2}
    assert pre['rows'][1]==after['rows'][1] and live.ordinary(after)
    corpse=dict(after['rows'][1],powers={'WEAK':2})
    assert not live.ordinary(dict(after,rows=[after['rows'][0],corpse]))
    assert not edition.checks.audit_transition(f,11,end) and not edition.checks.audit_frame(end)
    assert not end.action_gaps and end.policy_mask==end.supported_actions
    options=[k for k,v in enumerate(end.policy_mask) if v]
    run=json.loads((edition.HERE/'NATURAL.json').read_bytes())
    assert run['edition']==edition.interface_signature().state_sha256 and run['next_action'] in options
    out=dict(signature=run['edition'],original_measurements=rows,route=run,public_after_166=options,
             extra_corpse_status_accepted=False,model_hp=[12,8],model_weak=2)
    (edition.HERE/'VERIFIED.json').write_text(json.dumps(out,indent=2)+'\n')
    print(run['new_steps'],run['floor'],run['reason'],options,flush=True)
if __name__=='__main__':run()
