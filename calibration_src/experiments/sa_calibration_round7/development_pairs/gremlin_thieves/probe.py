from pathlib import Path
from ... import campaign, courier_process_sales as previous
from ...death_family import session as family
from ...death_family.verify import step
from ...ordinary_pairs.horn import cards
from ...ordinary_pairs.horn_shuffle import stream
from ...shop_range.audit import REL
from ...wall.verify import legal

HERE=Path(__file__).parent
SEEDS=(7039228807353301453,2997025683258633562,1779947905639916263)
PLAYER=next(b for b in family.schema()['base_blocks'] if b['name']=='player')
FIELD={v['name']:PLAYER['offset']+i for i,v in enumerate(PLAYER['fields'])}
def source(seed):
    return campaign.read(HERE.parent/'courier-stops-200'/f'{seed}.json')
def replay(module,seed,actions):
    spec=source(seed)['process_rng']
    e=module.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch'])
    s=module.make_session(e);f=s.reset(seed)
    for a in actions:f=step(s,f,a)
    return e,s,f
def snapshot(e,f):
    v=f.state.vector
    return dict(cash_hp=list(v[:3]),resources=list(v[898:908]),player={k:v[i] for k,i in FIELD.items() if v[i]},
                relics=[(REL.get(v[i]),v[i+1]) for i in range(32,112,2) if v[i]],belt=list(v[17:22]),piles=cards(e),
                rows=family.r3.ordinary.observer().inspect(e._source._env),shuffle_words=stream(e._source._env),public=legal(f),
                raw_rows=[list(z) for z in family.r3.ordinary.rows(e._raw.raw_base) if z[0]])
def run():
    result=[]
    for seed in SEEDS:
        a=source(seed)['actions'];e,s,f=replay(previous,seed,a[:-1]);before=snapshot(e,f)
        f=step(s,f,a[-1]);after=snapshot(e,f)
        result.append(dict(seed=seed,action=a[-1],before=before,after=after))
    campaign.write(HERE/'STATES.json',result)
if __name__=='__main__':run()
