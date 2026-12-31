"""Validate event HP, relic order, and delayed card pickup before exposing the return from the event."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..event_results import session as event
from ..event_leave import session as leave
from ..relic_switches import session as flags
from ..development_rewards.session import counter
from . import order

ids=event.relic_id
ROD, TAIL, ECTO, BANK = map(ids,("TUNGSTEN_ROD","LIZARD_TAIL","ECTOPLASM","MAW_BANK"))
COIN, GOLD_IDOL, BLOOM = map(ids,("OLD_COIN","GOLDEN_IDOL","MARK_OF_THE_BLOOM"))
REWARDS = {ids(name) for name in ("WHITE_BEAST_STATUE","INK_BOTTLE","TOXIC_EGG","FROZEN_EGG",
    "DARKSTONE_PERIAPT","THE_COURIER","WING_BOOTS","INCENSE_BURNER","OLD_COIN","GIRYA","OMAMORI")}
CHARGE = counter|{ids("INCENSE_BURNER"):1,COIN:0}
GAP = "r7_original_event_balance_receipt"


def box(v,w):
    old,post=event.relics(v),event.relics(w)
    if len(post)!=len(old)+1 or not set(dict(old)).isdisjoint({BLOOM}) or post[-1][0] in dict(old):
        return False
    found,charge=post[-1]
    if found not in REWARDS or charge!=CHARGE[found]:
        return False
    held=dict(old)
    blocked=held.get(event.OMAMORI,0)>1
    if post[:-1]!=tuple((r,c-int(r==event.OMAMORI and blocked)) for r,c in old):
        return False
    if event.deck(w)!=event.deck(v)+(() if blocked else ((event.REGRET,0),)):
        return False
    equipped=set(held)|{found}
    health=6*int(event.DARKSTONE in equipped and not blocked)
    coins=0 if ECTO in equipped else 300*int(found==COIN)+9*int(event.CERAMIC in equipped and not blocked)
    return w[:3]==(v[0]+health,v[1]+health,v[2]+coins)


def upgraded(v,w,seed):
    if ROD not in dict(event.relics(v)) or v[2971]<=1:
        return False
    effective=list(v)
    effective[2971]-=1
    return event.upgraded(tuple(effective),w,seed)


def settle(offer,source,engine,prior_switch):
    name,slot,v=offer.name,offer.physical,offer.vector
    current=source.state.vector
    if name=="Big Fish" and slot==2:
        return _local_dependencies(event.event_result,box=box)(name,slot,v,current,engine.seed)
    if name=="Shining Light" and slot==0:
        return _local_dependencies(event.event_result,upgraded=upgraded)(name,slot,v,current,engine.seed)
    if name!="World of Goop" or slot!=0 or tuple(v[2970:2979])!=(5,11,0,75,0,0,0,0,0):
        return None
    held=set(dict(event.relics(v)))
    if not held<={ids("RING_OF_THE_SNAKE"),TAIL,ECTO} or not (TAIL in held or ECTO in held):
        return None
    hp=v[0]-11
    if hp<=0:
        if not prior_switch or TAIL not in held or prior_switch[4] or any(v[17:22]):
            return None
        after=flags.reader().read(engine,source.engine_steps)
        if not after[4] or not after[0]:
            return None
        hp=max(1,int(v[1])//2)
    resources=(hp,v[1],v[2]+(0 if ECTO in held else 75))
    def expected(event_name,vector):
        return resources
    resolved=_local_dependencies(event.event_result,SLOTS={name:(0,)},quoted_result=expected)
    return resolved(name,slot,v,current,engine.seed)


def install(engine):
    order.install(engine)
    owner=engine._inner.delegate
    source=engine._source
    capture,submit=owner._capture,owner.step
    prior_switch=None
    def step(action,*,frame_id,action_version):
        nonlocal prior_switch
        with owner._lock:
            before=owner._current
            if (before is not None and frame_id==before.frame_id and action==110 and before.state.vector[6:10]==(1,0,3,event.IDS["World of Goop"]+1)
                    and TAIL in dict(event.relics(before.state.vector))):
                prior_switch=flags.reader().read(source._env,before.engine_steps)
            try:
                return submit(action,frame_id=frame_id,action_version=action_version)
            finally:
                prior_switch=None
    owner.step=step
    def receive(packet):
        transition=owner._transition
        f=capture(packet)
        if f.done or f.page!="EVENT_RESULT_UNVERIFIED" or not transition or not owner._event_pending:
            return f
        before,action,offer=transition
        if offer is None or action!=81+offer.physical:
            return f
        event.require(packet is owner._delegate._current and packet.frame_id==owner._source_id
            and f.engine_steps==packet.engine_steps==before.engine_steps+1,"Unrelated event settlement")
        vector=settle(offer,packet,source._env,prior_switch)
        if vector is None:
            return f
        owner._current=replace(f,state=replace(f.state,vector=vector),page="EVENT_RESULT",
            policy_mask=None,supported_actions=event.LEAVE,action_gaps=(GAP,))
        return owner._current
    owner._capture=receive
    return _local_dependencies(leave.install,GAPS={GAP})(engine)


project=_local_dependencies(leave.project,GAPS=leave.GAPS|{GAP})
