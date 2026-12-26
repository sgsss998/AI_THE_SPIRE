"""Replay the public trajectory and bind the physical storage order on both sides of the last turn."""
from dataclasses import replace
import gzip
import json
from ...double_split import session as seven
from ...death_family import session as family
from ...wall.verify import step,legal
from ..registered_courier_and_combat_rewards import edition as base
from . import recover

SOURCE=recover.HERE.parent/'registered_courier_and_combat_rewards'/'REPLAY18_slimes02.json.gz'

def inspect(e,f,extra):
    v=f.state.vector
    w=family.r3.ordinary.observer().inspect(e._source._env)
    return dict(page=f.page,done=f.done,floor=v[3],hp=v[0],block=v[900],turn=v[902],count=v[1770],legal=legal(f),
                rows=[list(v[i:i+52]) for i in [993,1045,1097,1149,1201,extra,extra+52]],
                moves=list(v[3168:3173])+list(v[extra+104:extra+106]),raw=w,
                kernel=seven.first.HOUSE.ROWS(e._raw.raw_base),base_steps=e._raw.engine_steps)

def run(ed=base,control=0,target=None,wait=False):
    path=SOURCE
    pair=json.loads(gzip.decompress(path.read_bytes()))
    assert pair['signature']['state_sha256']==base.interface_signature().state_sha256
    e=ed.make_engine();owner=ed.make_session(e)
    with ed.geometry.for_runtime(ed):
        extra=ed.geometry.describe(ed.interface_signature()).extra_at
    f=owner.reset(pair['seed']);observed={}
    negatives=[];elapsed=None
    for row in pair['rows']:
        i=row['index'];action=row['public_action']
        if i==290 and control:
            from .slime_survive import heal
            assert heal(e._source._env)
        if i==289 and target is not None:
            assert action==41 and target in (0,6)
            action=11 if target==0 else 204
        if action is not None:
            assert row['status']=='executed' and f.supported_actions[action],(i,action,f.page)
            previous=f
            f=step(owner,f,action)
            if i>=280:
                assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(previous,action,f)
            if i==290 and getattr(f,'final_rows',()):
                from ..registered_split_slime_terminal import roster
                evidence=family.r3.ordinary.observer().inspect(e._source._env)
                def changed(frame,idx,x):
                    v=list(frame.state.vector);v[idx]=x
                    return replace(frame,state=replace(frame.state,vector=tuple(v)))
                for label,b,a,n,w in (
                    ('wrong input',previous,169,f.slime_parent,evidence),
                    ('wrong initial count',changed(previous,1770,5),170,f.slime_parent,evidence),
                    ('first hit already lethal',changed(previous,900,0),170,f.slime_parent,evidence),
                    ('different first intent',changed(previous,1000,1),170,f.slime_parent,evidence),
                    ('terminal marked living',previous,170,changed(f.slime_parent,0,1),evidence),
                    ('different physical order',previous,170,f.slime_parent,dict(evidence,physical_order=[0,1,2,3])),
                    ('stale engine step',previous,170,f.slime_parent,dict(evidence,steps=evidence['steps']-1))):
                    assert not roster.last_turn(b,a,n,w),label
                    negatives.append(label)
            for _,extra_action in row.get('incidental_actions',[]):f=step(owner,f,extra_action)
        else:assert row['status']=='presentation_ack'
        if 280<=i<=290:observed[i]=inspect(e,f,extra)
        if wait and i==282:
            assert f.supported_actions[223] and f.corpse and not f.faded
            prior=f;f=step(owner,f,223);elapsed=inspect(e,f,extra)
            assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(prior,223,f)
            assert not f.supported_actions[223] and f.engine_steps==prior.engine_steps and f.frame_id!=prior.frame_id
    return dict(seed=pair['seed'],source=recover.native.digest(path),signature=ed.interface_signature().state_sha256,frames=observed,negative=negatives,passive=elapsed,target=target,hp_control=control)
if __name__=='__main__':
    d=run()
    out=recover.HERE/'SLIME_KERNEL_TRACE.json.gz'
    out.write_bytes(gzip.compress(json.dumps(d).encode(),mtime=0))
    for i,z in d['frames'].items():
        print(i,z['count'],z['hp'],z['raw']['physical_order'],[(x['id'],x['hp'],x['targetable'],x['powers']) for x in z['raw']['rows']],flush=True)
