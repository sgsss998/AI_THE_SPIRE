"""Compare both sides of the lethal threshold with the actual original queue and RNG."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
from . import candidate,session as rule
from ..registered_round22_original import original,model

HERE=Path(__file__).resolve().parent
def run():
    files=original.native.previous.campaign.files
    replay=original.HERE.parent/'registered_slime_and_purge_effects/originals/22.json.gz'
    history=json.load(gzip.open(replay))
    journal=files.sha(original.native.archive(22)/'ACTIONS.jsonl')
    assert journal==history['journal_sha256']
    with TemporaryDirectory() as folder:
        control=rule.build(folder,HERE/'HealthControl.cpp','_r7_three_sentries_survival')
    cases=[]
    for delta in (0,4):
        path=original.HERE/f'SENTRIES_plus{delta}.json.gz'
        doc=json.load(gzip.open(path))
        assert doc['status']=='settled' and doc['executed']==254 and doc['journal']==journal
        e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(history['seed'])
        for item in history['rows'][:-1]:
            if item['public_action'] is not None:f=model.step(s,f,item['public_action'])
        env=e._source._env
        pre=model.snapshot(e,f)
        if delta:
            assert control.heal(env)
            assert not control.heal(env)
        end=model.step(s,f,170)
        got=model.snapshot(e,end)
        last=doc['phases'][-1];initial=doc['phases'][0];g=doc['after']['game_state']
        assert pre['rng']['ai']==list(map(int,initial['ai']))
        assert got['rng']['ai']==list(map(int,last['ai']))
        assert g['current_hp']==got['hp']==(3 if delta else 0)
        assert bool(end.done)==(delta==0) and (not end.done or not any(end.supported_actions))
        assert got['turn']+1==last['turn'] and got['block']==last['block']
        assert bool(e._sentry_terminal_intent)==(delta==0)
        if delta:
            assert not last['queue'] and not last['current']
        else:
            assert last['current']=='DamageAction' and last['queue'][:1]==['RollMoveAction']
        movement={3:'SENTRY_BOLT',4:'SENTRY_BEAM'}
        expected=[]
        for i,actor in enumerate(g['combat_state']['monsters']):
            public=got['actors'][i];hidden=got['rng']['rows'][i]
            assert hidden['move_name']==movement[actor['move_id']]
            assert public[1:4]==[actor['current_hp'],actor['max_hp'],actor['block']]
            assert bool(public[6])==(not actor['is_gone'])
            if public[6]:
                shown=[1,actor['move_adjusted_damage'],actor['move_hits']] if actor['intent']=='ATTACK' else [6,0,0]
                assert public[7:10]==shown
            expected.append(dict(slot=i,alive=bool(public[6]),native_intent=actor['intent'],next_move=hidden['move_name'],shown=public[7:10]))
        issues=candidate.checks.audit_frame(end)
        transitions=candidate.checks.audit_transition(f,170,end)
        assert not issues and not transitions,(issues,transitions)
        cases.append(dict(extra_hp=delta,original=files.sha(path),before_hp=pre['hp']+delta,after_hp=got['hp'],
                          native_updates=len(doc['phases']),before_rng=pre['rng']['ai'],after_rng=got['rng']['ai'],
                          real_pending=last['queue'],actors=expected,done=end.done))
    files.write(HERE/'VERIFIED.json',dict(signature=candidate.interface_signature().state_sha256,replay=files.sha(replay),
                journal=journal,cases=cases))
    print([(x['extra_hp'],x['after_hp'],x['after_rng'][-1]) for x in cases],flush=True)
if __name__=='__main__':run()
