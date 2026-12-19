"""Replay elapsed original time as a public wait, recording its independent physical cause."""
from copy import copy
from types import SimpleNamespace
from . import clock

def source(frame,snap):
    mark=getattr(frame,'fungus_clock',None)
    if not mark or mark.settled or not frame.supported_actions[223] or not clock.carries(mark,frame.timed_parent):
        return
    g=snap['raw']['game_state'];b=g.get('combat_state') or {}
    actors=b.get('monsters',[])
    if (g['floor']!=mark.floor or len(actors)!=2 or g['screen_type'] not in ('NONE','HAND_SELECT')
            or [m['id'] for m in actors]!=['FungiBeast','SpikeSlime_M'] or actors[1]['is_gone']):
        return
    m=actors[0];v=frame.state.vector
    if (not m['is_gone'] or m['current_hp']!=0 or m['max_hp']!=mark.head[2] or
        actors[1]['current_hp']!=v[1046] or b['turn']!=v[902]+1 or g['current_hp']!=v[0]):
        return
    actual={p['id']:p['amount'] for p in m['powers']}
    known={name:int(mark.powers[k-10]) for k,name in ((21,'Strength'),(23,'Weakened'),(37,'Spore Cloud')) if mark.powers[k-10]}
    if actual not in (known,{}):return
    return dict(clear=not actual,original_sequence=snap['sequence'],original_hash=snap['raw_hash'],actor=m['id'],
                maximum=m['max_hp'],floor=mark.floor,observed=actual,retained=known)

def wrap(methods):
    previous=methods.wall.retail_replay
    def replay(journal,calls,**kwargs):
        wanted=kwargs['map_input'];factory=kwargs['session_factory']
        current=None
        events={}
        def map_input(row,f,e):
            nonlocal current
            current=row
            return wanted(row,f,e)
        def create(e):
            public=factory(e)
            def step(a,**args):
                n=public.step(a,**args)
                if current and a!=223:
                    detail=source(n,current['after'])
                    if detail and detail['clear']:
                        new=public.step(223,frame_id=n.frame_id,action_version=n.action_version)
                        assert new.engine_steps==n.engine_steps and new.fungus_clock.settled and n.frame_id!=new.frame_id
                        events[current['index']]=detail
                        return new
                return n
            return SimpleNamespace(reset=public.reset,step=step)
        opts=dict(kwargs,map_input=map_input,session_factory=create)
        results,tracked=previous(journal,calls,**opts)
        for row in results['rows']:
            if row['index'] in events:
                row['original_death_timer_elapsed']=events[row['index']]
                row.setdefault('incidental_actions',[]).append(('original_fungus_elapsed_no_command',223))
        return results,tracked
    def inspect(f,e,row):
        out=methods.inspect(f,e,row)
        evidence=source(f,row['before'])
        if evidence and not evidence['clear'] and 223 in out['unmatched_model_actions']:
            return dict(out,unmatched_model_actions=[n for n in out['unmatched_model_actions'] if n!=223],
                        available_native_wait=evidence)
        return out
    return SimpleNamespace(**dict(vars(methods),inspect=inspect,wall=SimpleNamespace(**dict(vars(methods.wall),retail_replay=replay))))
