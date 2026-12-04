"""Replay each actual original input and validate the independently observed death timer."""
import argparse
import gzip
import json
from pathlib import Path
from silent_env.runtime import StaleFrameError
from ..following_combat.capture import step
from ..registered_round22_original import original
from ..registered_round20_effects.model import horn
from . import edition,clock

HERE=Path(__file__).resolve().parent
BRANCHES=('fungus','fungus_wait','fungus_hand_wait','fungus_selected_wait','slime_target')
INPUT={'play 5 0':14,'play 5 1':24,'play 3':2,'key CARD_2':111,'key CONFIRM':172}
PILES=('hand','discard_pile','draw_pile','exhaust_pile')


def replay(mode, archive, journal_hash):
    path=original.HERE/f'ORIGINAL_{mode}.json.gz'
    doc=json.load(gzip.open(path))
    assert doc['status']=='settled' and doc['prefix']==162 and doc['journal']==journal_hash
    assert int(doc['seed']) % (1<<64)==archive['seed']
    engine=edition.make_engine()
    session=edition.make_session(engine)
    f=session.reset(archive['seed'])
    for row in archive['rows'][:162]:
        if row['public_action'] is not None:
            f=step(session,f,row['public_action'])
    env=engine._source._env
    private=horn.backend(env)
    ids=engine._source._backend.CARD_IDS
    links={}
    passed=[]
    updates=doc['updates']
    def powers(actor):
        return {p['id']:p['amount'] for p in actor['powers']}
    # This transition comes from consecutive original renders, independently of input timing.
    flips=[u['frame'] for a,u in zip(updates,updates[1:]) if a['actors'][0]['powers']
           and not u['actors'][0]['powers'] and u['actors'][0]['dead']]
    assert len(flips)==int(mode!='slime_target')
    for event in doc['states']:
        g=event['raw']['game_state']; b=g['combat_state']; player=b['player']
        native_frame=updates[event['frame']-1]
        assert native_frame['frame']==event['frame']
        elapsed=False
        if f.fungus_clock and not f.fungus_clock.settled and flips and event['frame']>=flips[0]:
            old=f
            f=step(session,f,223)
            assert f.engine_steps==old.engine_steps and f.frame_id!=old.frame_id and f.state.vector!=old.state.vector
            assert edition.checks.audit_transition(old,223,f)==[]
            try:
                step(session,old,223)
            except StaleFrameError:
                pass
            else:
                raise AssertionError('Expired clock frame still accepted')
            elapsed=True
        v=f.state.vector
        assert (v[0],v[900],v[901],v[902]+1)==(g['current_hp'],player['block'],player['energy'],b['turn'])
        assert v[clock.spores.VULNERABLE]==powers(player).get('Vulnerable',0)
        assert not f.action_gaps and f.policy_mask==f.supported_actions
        model_actors=horn.family.r3.ordinary.rows(v)[:2]
        for j,(actual,r) in enumerate(zip(b['monsters'],model_actors)):
            assert (actual['id'],r[0])==(('FungiBeast',clock.FUNGI),('SpikeSlime_M',clock.SPIKE))[j]
            assert (actual['current_hp'],actual['max_hp'],actual['block'],not actual['is_gone'])==(r[1],r[2],r[3],bool(r[6]))
            assert powers(actual)=={name:r[k] for k,name in ((21,'Strength'),(37,'Spore Cloud')) if r[k]}
            assert [(k,num) for k,num in enumerate(r) if k>=10 and num and k not in (21,37)]==[]
            if r[6]:assert r[8]==actual['move_adjusted_damage']
        piles=horn.cards(private)
        portions=[list(x) for x in piles[:3]]+[horn.card_reader().exhaust(env)]
        selected=tuple(engine._raw.choice_metadata['selection']['selected_original_slots_in_order'])
        hand=list(portions[0])
        if selected:
            assert len(selected)==1
            expected=g['screen_state']['selected']
            assert [links[c['uuid']] for c in expected]==[hand[j][1] for j in selected]
            portions[0]=[c for j,c in enumerate(hand) if j not in selected]
        for name,cards in zip(PILES,portions):
            native=b[name]
            projected=[(ids[c[0]-1],c[2]) for c in cards]
            observed=[(c['id'],c['upgrades']) for c in native]
            assert projected==observed,(mode,event['label'],name,projected,observed)
            for c,k in zip(native,cards):
                assert links.setdefault(c['uuid'],k[1])==k[1]
        assert len(set(links.values()))==len(links)
        rng=horn.moves(private)
        for key in ('ai','card','shuffle'):
            assert rng[key]==list(map(int,native_frame[key]))
        if mode=='slime_target':
            assert f.fungus_clock is None and not f.supported_actions[223]
        action=INPUT.get(event.get('command'))
        passed.append(dict(label=event['label'],frame=event['frame'],elapsed=elapsed,action=action,
                           powers=powers(b['monsters'][0]),slime_hp=b['monsters'][1]['current_hp'],model_clock=bool(f.supported_actions[223])))
        if action is not None:
            assert f.supported_actions[action]
            f=step(session,f,action)
    assert sum(p['elapsed'] for p in passed)==len(flips)
    return dict(mode=mode,original=original.native.previous.campaign.files.sha(path),rendered=len(updates),clear=flips,
                physical_cards=len(links),decisions=passed)


def run(branches):
    files=original.native.previous.campaign.files
    path=HERE.parent/'registered_slime_and_purge_effects/originals/22.json.gz'
    record=json.load(gzip.open(path))
    journal=files.sha(original.native.archive(22)/'ACTIONS.jsonl')
    assert journal==record['journal_sha256']
    rows=[replay(mode,record,journal) for mode in branches]
    if tuple(branches)==BRANCHES:
        files.write(HERE/'VERIFIED.json',dict(signature=edition.interface_signature().state_sha256,journal=journal,
                    replay=files.sha(path),branches=rows))
    print([(r['mode'],len(r['decisions']),r['clear']) for r in rows],flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('branches',nargs='*')
    run(cli.parse_args().branches or BRANCHES)
