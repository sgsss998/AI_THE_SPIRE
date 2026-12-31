"""Check native objects, card identities, zero-cost generation, two survivors and the consumed RNG on each branch."""
from ..registered_permanent_picker_belt.paired import bind_cards
from ..registered_selection_controls import source as inventory
from ...ordinary_pairs.horn import cards
from ..registered_three_shapes.position import read as streams
from ..fixed_hand_bottles.session import reader
from ...ordinary_pairs.brew.session import reader as potion
from . import edition,source,session
from ...nested_offers.session import available

def run():
    original,log=source.read();proofs=[]
    for a in range(4):
        filename=source.HERE/f'RETAIL_SPLIT_{a}.json';doc=source.files.read(filename);assert doc['source']==source.RETAIL and doc['status']=='settled' and doc['original_sha']==original['journal_sha256']
        e,s,f=source.replay(edition,259);names=e._source._backend.CARD_IDS;mapping={};option=None;records=[]
        for j,r in enumerate(doc['rows']):
            w=r['witness'];v=f.state.vector;real=g=log[259+j]['before']['raw']['game_state']
            assert tuple(w[k] for k in ('hp','max_hp','block','energy'))==(v[0],v[1],v[900],v[901])
            assert [session.offers.POT.get(x) for x in v[17:19]]==[{'PowerPotion':'POWER_POTION','Potion Slot':None}[x] for x in w['belt']]
            assert tuple(map(int,w['potion_rng']))==tuple(potion().stream(e._source._env));rnd=streams(e)
            for kind in ('card','shuffle'):assert list(map(int,w[kind+'_rng']))==rnd[kind]
            actors=[x for x in session.boss.ROWS(v) if x[0]];raw_actors=real['combat_state']['monsters']
            assert len(actors)==len(w['enemies'])==len(raw_actors)==3
            codes={session.boss.PARENT:'SlimeBoss',session.boss.CHILDREN[0]:'SpikeSlime_L',session.boss.CHILDREN[1]:'AcidSlime_L'}
            for pos,(actor,y,z) in enumerate(zip(actors,w['enemies'],raw_actors)):
                assert (codes[actor[0]],actor[1],actor[2],actor[3],bool(actor[4]),bool(actor[6]))==(y['id'],y['hp'],z['max_hp'],y['block'],y['gone'],not y['gone'])
                assert y['powers']=={p['id']:p['amount'] for p in z['powers']} and z['id']==y['id']
                amounts={k:actor[off] for k,off in session.battle.STATUS.items() if actor[off]}
                measured={'POISON':y['powers'].get('Poison',0),'WEAK':y['powers'].get('Weakened',0)}
                assert amounts=={k:x for k,x in measured.items() if x},(pos,amounts,measured)
                assert y['powers'].get('Split')==(-1 if pos!=1 else None)
                if pos==1:assert not any(actor[10:52])
            assert w['powers']=={p['id']:p['amount'] for p in real['combat_state']['player']['powers']}
            player=inventory.snapshot(e,f)['player'];mapped={'status_frail':'Frail','status_noxious_fumes':'Noxious Fumes'}
            assert {mapped[k]:z for k,z in player.items() if k.startswith('status_') and z}==w['powers']
            h,dis,draw=cards(e)[:3]
            for kind,pile in [('hand',h),('discard',dis),('draw',draw),('exhaust',reader().exhaust(e._source._env))]:
                actual=w[kind]
                if option and j==2 and kind=='hand':
                    assert actual[-1][1]==option and actual[-1][0] not in mapping and actual[-1][0] not in [c['uuid'] for c in doc['rows'][1]['menu']['cards']]
                    mapping[actual[-1][0]]=pile[-1][1]
                bind_cards(mapping,pile,actual,names,j==0)
                if j<2 or a==0:
                    key={'hand':'hand','discard':'discard_pile','draw':'draw_pile','exhaust':'exhaust_pile'}[kind]
                    seen=real['combat_state'][key]
                    if kind=='draw':
                        assert sorted((x[1],x[2]) for x in actual)==sorted((x['id'],x['upgrades']) for x in seen)
                    else:
                        assert [(x[1],x[2],x[3]) for x in actual]==[(x['id'],x['upgrades'],x['cost']) for x in seen]
            if j==1:
                offered=available(e,f,'POWER');assert [x['id'] for x in r['menu']['cards']]==list(offered)==[x['id'] for x in real['screen_state']['cards']]
                assert r['menu']['skip_available'] and real['screen_state']['skip_available'] and source.legal(f)==[110,111,112,177]
                if a<3:option=offered[a]
            records.append(dict(command=r['command'],raw=w['card_rng'],steps=f.engine_steps,action_gaps=list(f.action_gaps),menu=source.legal(f)))
            if j<2:
                act=70 if j==0 else (110+a if a<3 else 177);before=f;f=source.step(s,f,act)
                assert not edition.checks.audit_transition(before,act,f) and not edition.checks.audit_frame(f)
        proofs.append(dict(choice=a,native=source.files.sha(filename),name=option,rows=records,bindings=mapping))
    source.files.write(source.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,origin=original['journal_sha256'],tested=proofs));print('Retail and model checked',len(proofs),flush=True)
if __name__=='__main__':run()
