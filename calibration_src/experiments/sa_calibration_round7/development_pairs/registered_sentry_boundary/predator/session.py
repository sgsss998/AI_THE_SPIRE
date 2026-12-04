"""Settle poison and restore the original menu after Predator kills a second Sentry."""
from dataclasses import replace
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import shared_cleanup
from ..session import SENTRY, battle, louse, horn, horn_shuffle, decision_pages

POISON = battle.STATUS['POISON']
horn_gain = bind(louse.horn_gain, previous=SimpleNamespace(LOUSE={SENTRY}))

def position(vector):
    rows=louse.ROWS(vector)
    if vector[5:8]!=(20,9,1) or horn.HORN not in vector[32:112:2]:
        return None
    roster=tuple((r[0],r[2]) for r in rows if r[0])
    if len(roster)!=3 or any(kind!=SENTRY for kind,_ in roster):
        return None
    return (tuple(vector[3:8]),roster)

def pending(raw, action):
    v=raw.raw_base
    if type(action) is not int or not 10<=action<40 or not position(v):
        return None
    rows=louse.ROWS(v)
    target=(action-10)//10
    row=rows[target]
    if (len(louse.dead_slots(rows))!=1 or not row[6] or row[3] or not row[POISON]
            or sum(bool(x) for x in row[10:])!=1 or v[1253+6*(action%10)]!=louse.PREDATOR
            or not any(b.policy_id==action and b.operation=='fixed' and raw.backend_mask[b.simulator_id] for b in raw.bindings)):
        return None
    return target, int(row[0]), int(row[2]), int(row[POISON])

def install_engine(engine):
    src=engine._source
    if getattr(src,'_sentry_poison_settler',False): return engine
    previous_step,previous_capture=src.step,src._capture
    expected=None
    def step(action,*,frame_id):
        nonlocal expected
        with src._lock:
            state=src._current
            if state is not None and state.frame_id==frame_id:
                match=pending(state,action)
                if match: expected=(state.engine_steps+1,match)
            try: return previous_step(action,frame_id=frame_id)
            finally: expected=None
    def capture():
        nonlocal expected
        if expected and src._env.steps==expected[0]:
            n,args=expected
            expected=None
            if shared_cleanup.clear_dead_poison(src._env,*args):
                src._sentry_cleanup_receipt=(n,args[0])
        return previous_capture()
    src._capture=capture
    src.step=step
    src._sentry_poison_settler=True
    return engine

def install(owner):
    pages=decision_pages(owner)
    if pages._source is not None or getattr(pages,'_sentry_poison_menu',False): raise ValueError('Fresh position required')
    prior=pages._publish
    back=pages._backing
    confirmed=None
    saved=None
    def publish(frame):
        nonlocal saved,confirmed
        past,previous=saved,pages._source
        saved=None
        result=prior(frame)
        v=frame.state.vector
        key=position(v)
        raw,env=back._raw,back._source._env
        if frame.done or frame.page!='DELEGATED' or not key or raw is not back._source._current or raw.engine_steps!=frame.engine_steps:
            confirmed=None
            return result
        dead=louse.dead_slots(louse.ROWS(v))
        if len(dead)==1 and not result.action_gaps and result.supported_actions==result.policy_mask:
            if louse.PREDATOR in v[1253:1313:6]:
                saved=(frame,key,horn.cards(back),horn_shuffle.stream(env))
        if len(dead)!=2:
            confirmed=None
            return result
        action=getattr(pages,'_last_action',None)
        stamp=getattr(back._source,'_sentry_cleanup_receipt',None)
        if (past and past[0] is previous and past[1]==key and type(action) is int and 10<=action<40
                and previous.engine_steps+1==frame.engine_steps and previous.supported_actions[action]
                and stamp==(frame.engine_steps,(action-10)//10)
                and horn_gain(previous.state.vector,v,action%10,(action-10)//10,past[2],horn.cards(back),past[3],horn_shuffle.stream(env))):
            confirmed=(key,dead)
        if (confirmed!=(key,dead) or result.action_gaps!=('death_boundary_unknown',) or frame.action_gaps
                or frame.policy_mask!=frame.supported_actions):
            return result
        observed=battle.r3.ordinary.observer().inspect(env)
        if (observed['input']!=1 or observed['alive']!=1 or not observed['undecided'] or observed['physical_order']!=[0,1,2]
                or any(observed[k] for k in ('over','queue','card_queue','turn_ended','end_queued'))
                or any(m[k] for m in observed['rows'] for k in ('escaping','half_dead','will_escape'))
                or not battle.checked_bindings(frame,raw,env,set(dead),False)):
            return result
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(result,supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    pages._sentry_poison_menu=True
    return owner
