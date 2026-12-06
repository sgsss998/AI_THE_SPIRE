"""Targeted negative cases for the physical split and native public-action contract."""
from dataclasses import replace
from copy import deepcopy
from . import candidate,source,lineage
from ..following_combat.session import decision_pages
from ..registered_three_shapes.position import read

def changed(frame,index,value):
    v=list(frame.state.vector);v[index]=value
    return replace(frame,state=replace(frame.state,vector=tuple(v)))

def run(i):
    d=source.survey.campaign
    entry=next(x for x in d.read(source.survey.HERE/'SOURCE_52.json')['cases'] if x['index']==i)
    actions=source.capture.recover(entry)
    spec=entry['job']['process_rng'];e=candidate.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch'])
    s=candidate.make_session(e);pages=decision_pages(s);f=s.reset(entry['job']['seed'])
    for a in actions[:-1]:f=source.step(s,f,a)
    previous=pages._source;boss=pages._split_boss_row;h=read(e)
    result=source.step(s,f,actions[-1]);now=pages._source;w=lineage.boss.battle.r3.ordinary.observer().inspect(e._source._env)
    ids=tuple(x[0] for x in lineage.ROWS(now.state.vector));side=lineage.AFTER.index(ids)
    def birth(a=previous,b=now,action=actions[-1],rows=h,old=boss,retain=False):
        return lineage.birth(a,b,action,rows,old,side,retain)
    mark=birth();assert mark is not None
    offset=993+side*104;child=993+side*104
    wrong_stream=deepcopy(h);wrong_stream['rows'][2*side]['hp']+=1
    m=deepcopy(w);m['physical_order']=list(reversed(m['physical_order']))
    n=deepcopy(w);n['queue']=True
    o=deepcopy(w);o['rows'][2*side]['half_dead']=True
    bad=dict(without_boss=birth(old=None) is None,positive_control=bool(mark),
       above_threshold=birth(changed(previous,offset+1,previous.state.vector[offset+2])) is None,
       wrong_input=birth(action=172) is None,wrong_move_source=birth(rows=wrong_stream) is None,
       wrong_inherited_max=birth(previous,changed(now,child+2,now.state.vector[child+2]+1)) is None,
       wrong_turn=birth(previous,changed(now,902,now.state.vector[902]+1)) is None,
       wrong_order=not lineage.geometry(lineage.ROWS(now.state.vector),m,now.engine_steps,side),
       pending_queue=not lineage.geometry(lineage.ROWS(now.state.vector),n,now.engine_steps,side),
       reviving=not lineage.geometry(lineage.ROWS(now.state.vector),o,now.engine_steps,side))
    assert all(bad.values());return dict(index=i,side=side,checks=bad)
if __name__=='__main__':
    out=[run(i) for i in (1165,6115)]
    source.survey.campaign.write(source.HERE/'CONTROLS.json',out);print([(r['index'],len(r['checks'])) for r in out])
