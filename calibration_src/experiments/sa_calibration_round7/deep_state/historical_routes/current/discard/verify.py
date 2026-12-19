"""Exercise the actual hand identities and the discard pile through one-, two- and three-card queues."""
from hashlib import sha256
from pathlib import Path
from .....selection_inventory import physical
from .....selection_inventory.card_potions import session as entities
from ....endgame_search.tournament import at,step,read,write
from . import candidate
HERE=Path(__file__).resolve().parent
def run():
    cases=[]
    for pattern,k,elt in (('*-764-resume-boss-relic.json',1,True),('*-758-110-boss-relic.json',2,False),('*-771-resume-boss-relic.json',3,True)):
        src,=HERE.parent.glob(pattern);q=read(src);e,s,f=at(candidate,q['seed'],q['actions'])
        allids=lambda f:{a for a,on in enumerate(f.supported_actions) if on}
        core=e._source._env
        baseline=entities.extension().cards(core)
        hand=baseline[0];keys=sorted(row[1] for row in hand);choices=[]
        for target in range(len(hand)):
            base,meta=physical.shape(e,f);assert meta['pick_count']==k and not base.selected
            assert f.policy_mask==f.supported_actions and allids(f)==physical.model_button_inventory(f,e)|({70,105} if elt else set())
            i=base.remaining.index(target)
            f=step(s,f,110+i);a,_=physical.shape(e,f);assert a.selected==(target,) and f.supported_actions[179]
            assert entities.extension().cards(core)==baseline
            choices.append((i,hand[target][0],hand[target][1]))
            f=step(s,f,179);layout,_=physical.shape(e,f);assert layout==a.advance(179) and not layout.selected
        selected=[]
        for j in range(k):
            base,_=physical.shape(e,f);i=base.remaining[-1];selected.append(hand[i][1]);f=step(s,f,110+len(base.remaining)-1)
        assert f.supported_actions[172]
        f=step(s,f,172);after=entities.extension().cards(core);remain={x[1] for x in after[0]};actual={x[1] for x in after[1]}
        assert all(x in actual and x not in remain for x in selected)
        cases.append(dict(prefix=src.name,choices=choices,discard_count=k,selected_instances=selected,actual_discarded=after[1],result_page=f.page))
    write(HERE/'RESULT.json',dict(original=physical.original(),session_sha256=sha256((HERE/'session.py').read_bytes()).hexdigest(),cases=cases))
if __name__=='__main__':run()
