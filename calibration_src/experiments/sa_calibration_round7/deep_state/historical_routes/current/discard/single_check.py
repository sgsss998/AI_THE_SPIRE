from hashlib import sha256
from pathlib import Path
from ..first import HERE,read,write
from ..automaton.verify import at,step
from .. import acrobatics as edition
from .....selection_inventory import physical
from .....selection_inventory.card_potions import session as objects
def run():
    record=read(HERE/'avoid-elites.json');e,s,f=at(edition,record['seed'],record['actions'])
    grid=physical.shape(e,f)[0];before=objects.extension().cards(e._source._env);faces=before[0]
    assert len(faces)==7 and f.policy_mask==f.supported_actions and not any(f.state.vector[17:22])
    for slot in range(len(faces)):
        j=grid.remaining.index(slot);f=step(s,f,110+j);picked,_=physical.shape(e,f);assert picked.selected==(slot,)
        f=step(s,f,179);grid,_=physical.shape(e,f);assert grid==picked.advance(179) and objects.extension().cards(e._source._env)==before
    last=grid.remaining[-1];f=step(s,f,110+len(faces)-1);f=step(s,f,172);after=objects.extension().cards(e._source._env)
    assert faces[last][1] in {c[1] for c in after[1]} and faces[last][1] not in {c[1] for c in after[0]}
    write(HERE/'discard/ACROBATICS.json',dict(seed=record['seed'],prefix='avoid-elites.json',length=len(record['actions']),
        original=physical.original()['vanilla_jar'],initial_hand=faces,discarded=faces[last],remaining=after[0],source=sha256(Path(__file__).with_name('acrobatics.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
