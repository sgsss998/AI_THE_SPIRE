"""Cross every eligible physical source and selection order against the original Java transform."""
from itertools import permutations
from types import SimpleNamespace
from . import candidate,source,rules,session
from ...grids.original import transformations
from ..following_combat.capture import replay,step

def run():
    native_cases={};rows=[];summaries=[]
    for i in source.IDS:
        file=next(source.HERE.glob(f'ORIGINAL_{i}_*.json'));real=source.campaign.read(file);cfg=real['inputs']
        case=source.campaign.read(source.CASES/f'CASE_{i}.json')
        e,s,f=replay(candidate,case['job'],case['prefix'][:-1]);offer=f;f=step(s,f,case['prefix'][-1])
        env=e._source._env;raw=e._raw;cards=session.event.current_deck(e)
        required=len(real['picked']);pos=tuple(real['rows'][1]['shown']);names=e._source._backend.CARD_IDS
        rng=tuple(map(int,cfg['rng']))
        assert pos==session.positions(e,raw,cards,required) and not set(pos)&{r-1 for r in cfg['refs'] if r}
        p=SimpleNamespace(raw=raw,cards=cards,rng=rng,required=required)
        count=0;egg=[]
        for chosen in permutations(pos,required):
            result=rules.expected(e,p,chosen)
            assert result is not None and rules.settle(e,p,chosen),(i,chosen)
            after,stats,held,end=result
            assert len(after)==len(cards) and tuple(c for j,c in enumerate(cards) if j not in chosen)==after[:-required]
            stream=session.event.effects.Sequence(rng);outputs=[]
            for index,(card,up,_,_) in zip(chosen,after[-required:]):
                face=names[cards[index][0]-1];ids=next((pool for pool in session.event.POOLS.values() if face in pool),session.event.POOLS['green'])
                color='curse' if ids==session.event.POOLS['curse'] else 'colorless' if ids==session.event.POOLS['colorless'] else 'green'
                a,b,n=stream.state();key=(i,face,a,b,n)
                native_cases.setdefault(key,dict(seed=case['job']['seed'],floor=cfg['stats'][3],rng=[n,a,b],chosen=face,color=color))
                filtered=[x for x in ids if x!=face];new=filtered[stream.integer(len(filtered))]
                assert new==names[card-1] and new!=face
                outputs.append((key,new,up))
            assert stream.state()==end and stats==tuple(map(int,offer.state.vector[:3]))
            rows.append((i,chosen,outputs));count+=1
            if any(y[2] for y in outputs):egg.append((chosen,[y[1:] for y in outputs]))
        summaries.append(dict(index=i,required=required,eligible=list(pos),combinations=count,upgraded=len(egg),example=egg[:1]))
    calls=list(native_cases);retail=dict(zip(calls,transformations(list(native_cases.values())),strict=True))
    assert all(retail[k]==face for i,c,outs in rows for k,face,u in outs)
    assert len(calls)==len(retail)
    report=dict(signature=candidate.interface_signature().state_sha256,original_independent_draws=len(calls),
                full_physical_selections=len(rows),cases=summaries,
                transforms=[dict(index=k[0],source=k[1],rng=k[2:],product=retail[k]) for k in calls])
    source.campaign.write(source.HERE/'MATRIX.json',report)
    print(len(rows),len(calls),[(r['index'],r['upgraded'],r['example']) for r in summaries],flush=True)
if __name__=='__main__':run()
