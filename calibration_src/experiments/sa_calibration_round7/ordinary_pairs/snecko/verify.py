from collections import Counter
import gzip,json
from ..brew import session as brew
from ... import complete_ordinary_parties as old, physical_cards_and_bronze as parent,campaign
from ...death_family.verify import to
from ...wall.verify import step,legal
from ...combat_edges.last_stops.choices.session import cards
from . import candidate,session as oil
def run():
    directory=campaign.HERE/'regression'/old.interface_signature().state_sha256
    cases=campaign.read(directory/'PARTIAL_MENUS.json')['cases'];paths={}
    with gzip.open(directory/'games.jsonl.gz','rt') as p:
        for l in p:
            r=json.loads(l)
            if r['incomplete_action_sets']:paths[r['seed']]=r['actions']
    wanted=[(c['seed'],q) for c in cases for q in c['findings'] if oil.WIRE in q['potions']]
    result=[];ed=candidate.wrap(parent)
    for seed,q in wanted:
        slot=q['potions'].index(oil.WIRE);e,s,f=to(ed,seed,paths[seed][:q['index']]);k=oil.observer();env=e._source._env
        assert 70+slot not in q['legal'] and 105+slot in q['legal']
        assert {70+slot,105+slot}<=set(legal(f))
        initial=k.rng(env);objects=cards(e);offer=f
        f=step(s,f,70+slot)
        assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(offer,70+slot,f)
        assert k.rng(env)==initial and objects==cards(e) and not f.state.vector[17+slot]
        marks=list(f.state.vector[oil.START:oil.START+50]);found=[i for i,v in enumerate(marks) if v in (oil.DRAW,oil.DOUBLE,oil.COST)]
        assert len(found)==2 and found[1]==found[0]+1 and marks[found[1]]==oil.COST
        path=[]
        for i in range(15):
            if not any(k.queue(env)):break
            options=legal(f)
            aid=172 if 172 in options else next((a for a in options if 110<=a<170),None)
            assert aid is not None,(seed,q['index'],f.page,f.action_gaps)
            path.append(aid);f=step(s,f,aid)
        assert not any(k.queue(env)) and not any(n in (oil.DRAW,oil.COST,oil.DOUBLE) for n in f.state.vector[oil.START:oil.START+50])
        result.append(dict(seed=seed,index=q['index'],task=q['selection'],slot=slot,before_legal=q['legal'],available=legal(offer),queue_positions=found,queue=marks,settlement_inputs=path,final_legal=legal(f),rng_before=initial,rng_after=k.rng(env),hand=cards(e)[0]))
    assert len(result)==15
    campaign.write(oil.HERE/'BRANCHES.json',dict(batch=directory.name,hand_selection_counts=dict(Counter(r['task'] for r in result)),cases=result))
    print('15 historical hands settled',flush=True)
if __name__=='__main__':run()
