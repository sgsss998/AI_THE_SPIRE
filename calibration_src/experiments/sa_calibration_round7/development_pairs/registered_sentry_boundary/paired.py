"""Compare the original card/target menu, per-card piles, resources, intents and RNG streams."""
from ..registered_three_shapes import source as shapes
from ..registered_enemy_exits import original as cards
from ..following_combat.capture import replay,step
from . import source, edition

def check(engine, frame, native):
    snap = source.snapshot(engine, frame)
    hidden = snap['hidden']
    assert list(frame.state.vector[:5]) == [native[k] for k in ('hp','maximum','gold','floor','act')]
    assert tuple(frame.state.vector[900:903]) == (native['block'], native['energy'], native['turn']-1)
    assert not any(snap['belt'])
    living = [i for i,m in enumerate(native['actors']) if not m['gone']]
    menu = [170]
    for i, card in enumerate(native['hand']):
        if card[3]:
            if card[0] in ('Dash','Strike_G'): menu.extend((t+1)*10+i for t in living)
            elif card[0]=='Survivor': menu.append(i)
            else: raise ValueError(card[0])
    assert sorted(menu)==snap['public'] and not frame.action_gaps and frame.policy_mask==frame.supported_actions
    assert not edition.checks.audit_frame(frame)
    for src, original, move in zip(snap['rows']['rows'],native['actors'],hidden['rows'],strict=True):
        assert src['id']=='SENTRY' and original['id']=='Sentry'
        assert (src['hp'],src['max'],src['block'],src['targetable'])==(original['hp'],original['maximum'],original['block'],not original['gone'])
        assert {k.upper():v for k,v in original['powers'].items()}==src['powers']
        assert original['intent']=={'SENTRY_BOLT':'DEBUFF','SENTRY_BEAM':'ATTACK'}[move['move_name']]
    for group, original in zip([*snap['piles'][:3],snap['exhaust']],('hand','discard','draw','exhaust'),strict=True):
        assert [(snap['names'][c[0]-1],c[2]) for c in group]==[(c[0],c[1]) for c in native[original]], original
    for rng in ('ai','card','shuffle'): assert hidden[rng]==list(map(int,native['hidden'][rng]))
    inv = {name: key for key, name in cards.REL.items()}
    assert [[cards.paired.native_relic(inv[key]),int(n)-1] for key,n in snap['relics']] == native['held']
    return dict(menu=sorted(menu), actors=native['actors'], hand=[c[0] for c in native['hand']],
                hp=native['hp'], block=native['block'], energy=native['energy'])

def run():
    job, actions = source.inputs()
    e,s,f = replay(edition,job,actions[:-1])
    path = source.HERE/'RETAIL_21.json'
    doc = source.campaign.read(path)
    assert doc['case']==source.campaign.sha(source.HERE/'CASE.json') and doc['peer']==source.campaign.sha(shapes.HERE/'peer.py')
    from experiments.ordinary_reward_hooks193.audit import RETAIL
    assert doc['source']==RETAIL
    rows = [check(e,f,doc['rows'][0])]
    for n,a in enumerate([actions[-1],21],1):
        after = step(s,f,a)
        assert not edition.checks.audit_transition(f,a,after)
        f=after
        rows.append(check(e,f,doc['rows'][n]))
    assert rows[1]['menu']==[4,11,12,13,21,22,23,170]
    source.campaign.write(source.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,
        retail=doc['source'], source=source.campaign.sha(path), case=doc['case'], rows=rows))
    print(rows[1]['menu'],rows[2]['actors'],flush=True)

if __name__=='__main__':
    run()
