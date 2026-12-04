"""Check physical monster list (including both corpses), intents, pile identities, RNG and original inputs to death."""
from . import edition,position,move
from .. import source,session,paired as first
from ...fixed_hand_bottles.session import reader as piles
from ....background_native.offscreen_probe import RETAIL
H=position.HERE
INTENTS={'UNKNOWN':17,'ATTACK':1,'ATTACK_DEBUFF':3,'DEBUFF':6}
MON={name:session.family.MONSTERS[key]+1 for name,key in zip(('SlimeBoss','SpikeSlime_L','SpikeSlime_M','AcidSlime_L'),('SLIME_BOSS','SPIKE_SLIME_L','SPIKE_SLIME_M','ACID_SLIME_L'))}

def compare(f,e,row):
    if f.done:
        assert row['ui']=='GAME_OVER' and row['hp']==0 and not row['outcome']['victory']
        return
    v=f.state.vector
    assert list(v[:3])==[row['hp'],row['max_hp'],row['gold']] and v[901]==row['player']['energy'] and v[900]==row['player']['block'] and v[902]+1==row['turn']
    names=e._source._backend.CARD_IDS
    hand,discard,draw,*_=session.cards(e)
    for k,pile in [('hand',hand),('draw',draw),('discard',discard),('exhaust',piles().exhaust(e._source._env))]:
        assert first.sigcard(pile,names)==[[c[0],c[1],c[3],c[4]] for c in row['objects'][k]],k
    live=not f.done
    for sim,real in zip(session.split_boss.ROWS(v),row['actors']):
        dmg=max(0,real['move_adjusted_damage'])
        expected=(MON[real['id']],real['current_hp'],real['max_hp'],real['block'],not real['is_gone'],INTENTS[real['intent']],dmg,int(dmg>0))
        got=(*sim[:4],bool(sim[6]),*sim[7:10])
        assert got==expected,(f.engine_steps,real['id'],got,expected)
    assert len(row['actors'])==v[1770] and not row['objects']['specimen_death']
    ai,hp=move.reader().read(e._source._env).values()
    # Collected by separately compiled original and C++ observers.
    assert [int(n) for n in row['objects']['ai']]==list(ai) and [int(n) for n in row['objects']['hp_rng']]==list(hp)
    assert not f.action_gaps and f.policy_mask==f.supported_actions and not edition.checks.audit_frame(f)

def check(file,acts):
    path=H/file;doc=source.campaign.read(path);cfg=source.campaign.read(H/'INPUT.json')
    assert doc['source']==RETAIL and doc['input']==source.campaign.sha(H/'INPUT.json')
    _,job=source.data();e,s,f=source.replay(edition,job,cfg['prefix'][:-1])
    proof=[];uuid_to_id={}
    for j,row in enumerate(doc['rows']):
        compare(f,e,row)
        if not f.done:
            for pile in ('hand','draw','discard','exhaust'):
                for c in row['objects'][pile]:
                    prev=uuid_to_id.setdefault(c[2],c[3]);assert prev==c[3]
            proof.append(dict(hp=int(f.state.vector[0]),actors=[[c['id'],c['current_hp'],c['intent'],c['move_adjusted_damage']] for c in row['actors']],menu=source.legal(f)))
        else:proof.append(dict(death=True,original_outcome=row['outcome']))
        if j<len(acts):
            a=acts[j];assert a in source.legal(f)
            if 10<=a<60:
                idx=a//10-1;assert row['command']==f'play {a%10+1} {idx}' and not row['actors'][idx]['is_gone']
            old=f;f=source.step(s,f,a);assert not edition.checks.audit_transition(old,a,f)
    return dict(evidence=source.campaign.sha(path),frames=len(proof),actions=acts,states=proof)

def run():
    samples=[check(f'RETAIL_{k}.json',[170,(k+1)*10+2]) for k in (0,2,4)]
    samples.append(check('TERMINAL.json',[170,33,32,170]))
    alt=source.campaign.read(H/'ALT_PARENT_MOVE.json')
    m=alt['rows'][1]['actors'][1]
    assert alt['predicted_rolls'][2]<30 and m['intent']=='ATTACK_DEBUFF' and m['move_adjusted_damage']==18 and m['is_gone']
    test=source.campaign.read(H/'PARENT_MOVES.json');assert len(test['rolls'])==100
    rules=source.campaign.read(H/'ROLLS.json')
    assert any('spike in 51 3 10' in z for z in rules['rolls']) and any('spike out 51' in z for z in rules['rolls'])
    source.campaign.write(H/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,branches=samples,retail_frames=sum(r['frames'] for r in samples),
        original_rule_move_inputs=len(test['rolls']),original_roll=rules['rolls'],alternate_parent_roll=alt['predicted_rolls']))
    print(sum(r['frames'] for r in samples),flush=True)
if __name__=='__main__':run()
