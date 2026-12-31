"""Check the signed composition against prior independent Ectoplasm, two-purse, and Specimen controls."""
from hashlib import sha256
from pathlib import Path
from ..... import physical_cards_and_bronze as edition
from .....development_rewards.encounters import session as rooms
from .....death_family import session as physical
from ....endgame_search.tournament import at,step,read,write
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
def run():
    rows=read(ROOT/'ordinary_rewards/INPUTS.json')
    checks=[]
    for seed in (6052978645707300996,4702356537067780413):
        q=next(r for r in rows if r['seed']==seed);e,s,f=at(edition,seed,q['actions'])
        owner=e._inner.delegate._reward
        initial=f.state.vector;actions=[]
        assert f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions
        for op in ('gold','open','card','proceed'):
            a=next(a for a,(k,i) in owner.choices.items() if k==op);v=f.state.vector;actions.append(a)
            if op=='card':
                j=owner.choices[a][1];wanted=owner.rows[j][1:3]
            f=step(s,f,a);w=f.state.vector
            if op=='gold':assert w[2]==v[2]+(0 if seed==6052978645707300996 else 30)
            if op=='card':assert rooms.game.deck(w)==rooms.game.deck(v)+(tuple(map(int,wanted)),)
        assert f.page=='BOSS_CHEST_ROOM' if seed==6052978645707300996 else f.state.vector[6]==5
        checks.append(dict(seed=seed,prefix=len(q['actions']),additional_inputs=actions,start_gold=initial[2],final_gold=f.state.vector[2],
                           destination=f.page,original_reference='ordinary_rewards/RESULT.json'))
    prior=read(ROOT/'combat_edges/last_stops/RESULT.json')
    specimen=next(x for x in prior['cases'] if x['seed']==17000044)
    e,s,f=at(edition,specimen['seed'],specimen['prefix']);actors=physical.r3.ordinary.observer().inspect(e._source._env)
    assert actors['has_specimen'] and any(not a['targetable'] for a in actors['rows'])
    dead=[i for i,row in enumerate(actors['rows']) if not row['targetable']];rights=[i for i,on in enumerate(f.supported_actions) if on]
    assert rights and all(a//10-1 not in dead for a in rights if 10<=a<60)
    assert all(not actors['rows'][i]['powers'].get('POISON') for i in dead)
    chosen=next(a for a in rights if 10<=a<60);out=step(s,f,chosen)
    checks.append(dict(seed=specimen['seed'],prefix=len(specimen['prefix']),public_inputs=[chosen],dead=dead,physical=actors['rows'],
                       old_mask=specimen['actions'],current=rights,original_method=prior['retail_rules']['methods']['relics.TheSpecimen.onMonsterDeath(Lcom/megacrit/cardcrawl/monsters/AbstractMonster;)V']))
    write(HERE/'COMPATIBILITY.json',dict(edition=edition.interface_signature().state_sha256,cases=checks))
if __name__=='__main__':run()
