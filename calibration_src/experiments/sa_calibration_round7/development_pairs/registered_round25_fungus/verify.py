"""Test fast inputs, elapsed time, and selecting the surviving monster against original card instances."""
import gzip
import json
from . import edition,clock,original
from ..registered_round22_fungus import verify as checks

COMMANDS={'play 2 0':11,'play 2 1':21,'play 3':2,'play 3 1':22}
def replay(mode,record,signature):
    path=original.HERE/f'ORIGINAL_{mode}.json.gz'
    doc=json.load(gzip.open(path))
    assert doc['prefix']==261 and doc['status']=='settled' and doc['journal']==signature and int(doc['seed'])%(1<<64)==record['seed']
    engine=edition.make_engine();session=edition.make_session(engine);f=session.reset(record['seed'])
    for row in record['rows'][:261]:
        if row['public_action'] is not None:f=checks.step(session,f,row['public_action'])
    updates=doc['updates'];changes=[u['frame'] for a,u in zip(updates,updates[1:]) if a['actors'][0]['powers']
                    and not u['actors'][0]['powers'] and u['actors'][0]['dead']]
    assert len(changes)==int(mode!='other')
    backend=checks.horn.backend(engine._source._env);links={};compared=[]
    for entry in doc['states']:
        g=entry['raw']['game_state'];b=g['combat_state'];w=updates[entry['frame']-1]
        mark=f.fungus_clock
        if mark and not mark.settled and changes and entry['frame']>=changes[0]:
            before=f;f=checks.step(session,f,223)
            assert not edition.checks.audit_transition(before,223,f) and before.engine_steps==f.engine_steps
            try:checks.step(session,before,223)
            except checks.StaleFrameError:pass
            else:raise AssertionError('Expired death timer accepted')
        v=f.state.vector
        assert not f.action_gaps and f.policy_mask==f.supported_actions and not edition.checks.audit_frame(f)
        assert (v[0],v[900],v[901],v[902]+1)==(g['current_hp'],b['player']['block'],b['player']['energy'],b['turn'])
        assert v[clock.spores.VULNERABLE]=={x['id']:x['amount'] for x in b['player']['powers']}.get('Vulnerable',0)
        for r,native,actual in zip(checks.horn.family.r3.ordinary.rows(v),b['monsters'],w['actors']):
            assert r[0]=={'FungiBeast':clock.FUNGI,'SpikeSlime_M':clock.SPIKE}[native['id']]
            assert actual['id']==native['id'] and actual['hp']==native['current_hp']
            assert (r[1],r[2],r[3],bool(r[6]))==(native['current_hp'],native['max_hp'],native['block'],not native['is_gone'])
            assert {x['id']:x['amount'] for x in native['powers']}=={k:r[j] for j,k in ((23,'Weakened'),(37,'Spore Cloud')) if r[j]}
            assert all(not n for j,n in enumerate(r) if j>=10 and j not in (23,37))
            if r[6]:
                if native['intent']=='BUFF':assert (r[7:10],native['move_adjusted_damage'])==((5,0,0),-1)
                else:assert native['intent']=='ATTACK_DEBUFF' and r[7:10]==(3,native['move_adjusted_damage'],native['move_hits'])
        model=checks.horn.cards(backend)
        for name,stack in zip(checks.PILES,[*model[:3],checks.horn.card_reader().exhaust(engine._source._env)],strict=True):
            natives=b[name]
            assert [(engine._source._backend.CARD_IDS[c[0]-1],c[2]) for c in stack]==[(c['id'],c['upgrades']) for c in natives]
            for x,y in zip(stack,natives):assert links.setdefault(y['uuid'],x[1])==x[1]
        assert len(links)==len(set(links.values()))
        rng=checks.horn.moves(backend)
        assert all(rng[key]==list(map(int,w[key])) for key in ('ai','card','shuffle'))
        if mode=='other':assert not f.fungus_clock and not f.supported_actions[223]
        compared.append(dict(phase=entry['label'],native_frame=w['frame'],fungus_power=w['actors'][0]['powers'],
                             pending=bool(f.supported_actions[223]),other_hp=w['actors'][1]['hp']))
        if 'command' in entry:
            a=COMMANDS[entry['command']];previous=f;f=checks.step(session,f,a)
            assert not edition.checks.audit_transition(previous,a,f)
    return dict(mode=mode,original=original.native.previous.campaign.files.sha(path),physical_cards=len(links),fade=changes,compared=compared)

def run():
    files=original.native.previous.campaign.files
    path=original.HERE.parent/'registered_combat_timing_and_retain/originals/25.json.gz'
    record=json.load(gzip.open(path))
    sig=files.sha(original.native.archive(25)/'ACTIONS.jsonl')
    assert record['journal_sha256']==sig
    rows=[replay(m,record,sig) for m in ('fast','wait','other')]
    files.write(original.HERE/'VERIFIED.json',dict(signature=edition.interface_signature().state_sha256,journal=sig,route=files.sha(path),cases=rows))
    print([(r['mode'],r['fade'],len(r['compared'])) for r in rows],flush=True)
if __name__=='__main__':run()
