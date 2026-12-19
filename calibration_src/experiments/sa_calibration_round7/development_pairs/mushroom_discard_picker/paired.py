"""Bind retail UUIDs to simulator occurrences before the kill, and keep them bound across every subsequent command."""
from . import edition,original,session
from ..following_combat.capture import replay,step,legal
from ...ordinary_pairs.horn import cards
from ...background_native.offscreen_probe import RETAIL

PILENAMES=('hand','discard','draw','exhaust')
def grouped(e,f):
    piles=cards(e)
    return {k:piles[j] for j,k in enumerate(PILENAMES)}
def retail_cost(c,names):
    # The simulator encodes the unplayable curses as -3. The original clients use -2.
    return -2 if c[4]==-3 and names[c[0]-1] in ('AscendersBane','Doubt') else c[4]

def bindings(e,f,row):
    result={}
    for name,pile in grouped(e,f).items():
        assert len(row[name])==len(pile)
        for (face,uid,cost,up),sim in zip(row[name],pile):
            assert uid not in result and sim[1] not in result.values()
            assert (face,cost,up)==(e._source._backend.CARD_IDS[sim[0]-1],retail_cost(sim,e._source._backend.CARD_IDS),sim[2])
            result[uid]=sim[1]
    return result

def check(e,f,retail,by_uuid):
    v=f.state.vector;rights=legal(f);schema=session.FIELD
    assert (retail['hp'],retail['max_hp'],retail['gold'],retail['block'],retail['energy'])==(
        v[0],v[1],v[2],v[schema['block']],v[schema['energy']])
    assert sum(p['amount'] for p in retail['powers'] if p['id']=='Vulnerable')==v[schema['status_vulnerable']]
    assert [p[0] for p in retail['belt']]==['LiquidMemories' if n else 'Potion Slot' for n in v[17:19]]
    assert v[16]==2 and len(retail['belt'])==2
    assert retail['relics']==[['Ring of the Snake',-1],['NeowsBlessing',-2],['Incense Burner',int(v[37])-1]]
    raw=e._raw;names=e._source._backend.CARD_IDS
    proof={}
    for name,stack in grouped(e,f).items():
        a=[(face,by_uuid[uid],cost,up) for face,uid,cost,up in retail[name]]
        b=[(names[c[0]-1],c[1],retail_cost(c,names),c[2]) for c in stack]
        assert a==b,(name,a,b)
        proof[name]=[(r[1],r[2]) for r in b]
    rows=session.battle.r3.ordinary.rows(v)
    for i,(m,r) in enumerate(zip(retail['enemies'],rows[:3],strict=True)):
        assert m['id']=='FungiBeast' and r[0]==session.MUSHROOM
        assert (m['current_hp'],m['max_hp'],m['block'],m['is_gone'])==(*r[1:4],not bool(r[6]))
        observed={p['id']:p['amount'] for p in m['powers']}
        assert observed=={n:int(r[s]) for n,s in (('Weakened',session.WEAK),('Spore Cloud',session.SPORE)) if r[s]},(i,observed,r[10:])
    assert not any(rows[3]) and not any(rows[4]) and not edition.checks.audit_frame(f)
    if retail['ui']=='GRID':
        assert f.page==session.memory.PAGE and f.policy_mask==f.supported_actions and not f.action_gaps
        assert rights==list(range(110,116))
        assert retail['grid']==retail['discard'] and retail['flags']['num_cards']==1 and not retail['flags']['any_number']
        assert retail['flags']['confirm_up']==False and not {'skip','cancel','end','potion','play'}&set(retail['rights'])
        assert all(not use and not discard for _,use,discard in retail['belt'])
        assert [c['source_ref']['public_slot'] for c in raw.choice_metadata['choices']]==list(range(6))
    return dict(controls=rights,stacks=proof,energy=retail['energy'],hp=retail['hp'],gaps=f.action_gaps)

def run():
    c=original.campaign.read(original.SOURCE);start=c['actions'][:-3];assert c['actions'][-3:]==[30,2,70]
    results=[]
    for pos in range(6):
        path=original.HERE/f'RETAIL_{pos}.json';native=original.campaign.read(path)
        assert native['source']==RETAIL and native['fixture_sources']['MushroomMemory.java']==original.campaign.sha(original.HERE/'MushroomMemory.java')
        e,s,f=replay(edition,c['job'],start);rows=native['rows'];lookup=bindings(e,f,rows[0]);states=[]
        inputs=[30,2,70,110+pos]+([13+10*(pos-3)] if pos in (3,4) else [])
        assert len(rows)==len(inputs)+1,(pos,len(rows))
        for j,row in enumerate(rows):
            checked=check(e,f,row,lookup)
            if j<len(inputs):
                a=inputs[j];assert a in legal(f),(pos,j,a,legal(f),f.action_gaps)
                old=f;f=step(s,f,a)
                assert not edition.checks.audit_transition(old,a,f)
                checked.update(action=a,native_command=row['command'])
            states.append(checked)
        chosen=rows[3]['grid'][pos];assert rows[4]['hand'][-1][:2]==chosen[:2] and rows[4]['hand'][-1][2]==0
        assert rows[4]['discard']==rows[3]['discard'][:pos]+rows[3]['discard'][pos+1:]
        if pos in (3,4):
            assert rows[3]['grid'][3][1]!=rows[3]['grid'][4][1]
            assert rows[5]['discard'][-1][1]==chosen[1] and rows[4]['energy']==rows[5]['energy']==0
            target=pos-3;assert rows[4]['enemies'][target]['current_hp']-rows[5]['enemies'][target]['current_hp']==6
        results.append(dict(position=pos,card=chosen[0],selected_uuid=chosen[1],sim_entity=lookup[chosen[1]],native_sha=original.campaign.sha(path),states=states))
    original.campaign.write(original.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,seed=c['job']['seed'],
        retail_sha=RETAIL,frames=sum(len(v['states']) for v in results),commands=sum(len(v['states'])-1 for v in results),choices=results))
if __name__=='__main__':run()
