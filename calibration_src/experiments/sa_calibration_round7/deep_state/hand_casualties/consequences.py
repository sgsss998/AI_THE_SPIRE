from dataclasses import replace
from .verify import HERE,io,example,step,cards,family
from .session import hand_menu
from ...combat_edges.residual import retail

def run():
    row=next(x for x in io.read(HERE/'BASELINE.json') if x['seed']==8000024)
    records=[];rejections=[]
    for j in range(3):
        e,s,f,_,_=example(row);before=cards(e);picked=before[0][j]
        if not j:
            inner=e._current;raw=e._raw;w=family.r3.ordinary.observer().inspect(e._source._env)
            assert hand_menu(e,inner,raw,w)
            cases={'wrong_phase':(inner,dict(w,input=1)),'wrong_queue':(inner,dict(w,queue=0))}
            values=list(inner.state.vector);values[1253]+=1
            cases['different_card']=(replace(inner,state=replace(inner.state,vector=tuple(values))),w)
            flags=list(inner.supported_actions);flags[170]=True
            cases['unexpected_end_turn']=(replace(inner,supported_actions=tuple(flags)),w)
            for name,(changed,observed) in cases.items():
                assert not hand_menu(e,changed,raw,observed),name
                rejections.append(name)
        for a in (110+j,172,170):f=step(s,f,a)
        hand,_,_,pending,counts=cards(e)
        new=hand[:3];identities={x[1] for group in before[:3] for x in group}
        assert not f.done and not pending and not counts and len({x[1] for x in new})==3 and all(
            x[1] not in identities and x[0]==picked[0] and x[2:]==picked[2:] for x in new)
        records.append(dict(source_card=picked[0],source_instance=picked[1],retrieved=[c[1] for c in new],turn_start_hp=f.state.vector[0]))
    result=dict(seed=row['seed'],controls_rejected=rejections,cards=records,curl_original_rules=retail.rules())
    io.write(HERE/'CONSEQUENCES.json',result)
    return result
if __name__=='__main__':run()
