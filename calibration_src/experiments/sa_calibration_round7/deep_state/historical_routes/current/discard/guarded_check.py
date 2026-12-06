"""Apply every carried Poison Potion target, or discard it, on the actual nine-card grid."""
from pathlib import Path
from hashlib import sha256
from .. import guarded as edition
from ..first import HERE,read,write
from ..automaton.verify import at,step
from ..shape_offers.session import battle
from .....selection_inventory.card_potions import session as cards
from .....selection_inventory import physical
def actors(e):
    w=battle.r3.ordinary.observer().inspect(e._source._env)
    return w,[w['rows'][x]['powers'].get('POISON',0) for x in w['physical_order']]
def run():
    old=next(p for p in HERE.glob('dagger-6-*.json') if read(p)['stop']);row=read(old);results=[]
    for target in (75,80,85,105):
        e,s,f=at(edition,row['seed'],row['actions'])
        legal={i for i,on in enumerate(f.supported_actions) if on};assert legal==set(range(110,119))|{75,80,85,105} and f.policy_mask==f.supported_actions
        w,start=actors(e);assert w['physical_order']==[1,2,4];objects=cards.extension().cards(e._source._env);layout,_=physical.shape(e,f)
        f=step(s,f,target);w,queued=actors(e);assert queued==start and f.state.vector[17]==0
        assert physical.shape(e,f)[0]==layout and cards.extension().cards(e._source._env)==objects
        f=step(s,f,110);f=step(s,f,172);w,final=actors(e)
        assert [v-u for u,v in zip(start,final)]==[6*int(target!=105 and j==(target-75)//5) for j in range(3)]
        assert {x[1] for x in cards.extension().cards(e._source._env)[1]}>= {objects[0][0][1]}
        results.append(dict(action=target,underlying_slot=None if target==105 else w['physical_order'][(target-75)//5],prior=start,after_drink=queued,after_selection=final,discarded_card=objects[0][0]))
    write(HERE/'discard/GUARDED.json',dict(prefix=old.name,branches=results,vanilla=physical.original()['vanilla_jar'],
          source=sha256(Path(__file__).with_name('guarded_picker.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
