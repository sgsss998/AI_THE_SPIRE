"""A witnessed turn-start poison tick can trigger or precede the Slime Boss's split."""
from dataclasses import replace
from ....combat_rewards import split_boss as base
from ....death_family import session as ordinary

POISON=ordinary.STATUS["POISON"]
WEAK=ordinary.STATUS["WEAK"]
ATTACK=ordinary.schema()["enums"]["Intent"]["ATTACK"]+1


def receipt(before,frame,action):
    a,b=before.state.vector,frame.state.vector
    m=base.ROWS(a)[0]
    if (m[0]!=base.PARENT or not m[POISON] or any(m[i] for i in range(10,52) if i not in (POISON,WEAK))
            or m[3] or action!=170 or before.done or before.page!="DELEGATED" or frame.page!=before.page
            or not before.supported_actions[170] or a[3:10]!=b[3:10] or a[6:8]!=(9,1)
            or b[902]!=a[902]+1 or frame.engine_steps!=before.engine_steps+1):return None
    hp=int(m[1]-m[POISON])
    if not 0<hp<=m[2]//2 or base.ROWS(b)[0][1:3]!=(hp,hp):return None
    if not (m[7]==base.SPLIT_INTENT and m[1]<=m[2]//2 or m[7]==ATTACK and m[1]>m[2]//2):return None
    # Original PoisonLoseHpAction deals HP_LOSS before takeTurn. SlimeBoss.damage
    # crosses the threshold and immediately changes its next move if necessary.
    after_poison=list(a)
    after_poison[994]=hp
    after_poison[1000:1003]=(base.SPLIT_INTENT,0,0)
    ticked=replace(before,state=replace(before.state,vector=tuple(after_poison)))
    return base.split_receipt(ticked,frame,None,action)


def attach(owner):
    node=owner
    while not isinstance(node,ordinary.r3.TransitionSession):
        node=next((v for k,v in vars(node).items() if k in ("delegate","base","owner","_owner")),None)
        if node is None:raise ordinary.r3.InterfaceMismatch("Missing split-boss decision owner")
    pages=node.pages
    if pages._source is not None or getattr(pages,"_poison_split",False):raise ordinary.r3.InterfaceMismatch("Attach once before reset")
    original=pages._publish
    def observed(f):
        last=pages._source
        result=original(f)
        if last is None or getattr(pages,"_split_boss_row",None):return result
        proof=receipt(last,f,getattr(pages,"_last_action",None))
        if not proof:return result
        e=pages._backing;raw=e._source._current;v=f.state.vector
        if raw is not e._raw or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=ordinary.r3.ordinary.observer().inspect(e._source._env)
        actors=w["rows"]
        if (w["physical_order"]!=[0,-1,2] or w["alive"]!=2 or w["steps"]!=f.engine_steps
                or [m["id"] for m in actors]!=["SPIKE_SLIME_L","INVALID = 0","ACID_SLIME_L"]
                or any(m["half_dead"] or m["escaping"] or m["will_escape"] for m in actors)
                or [m["targetable"] for m in actors]!=[True,False,True]
                or any((m["hp"],m["max"],m["block"])!=r[1:4] for m,r in zip(actors,base.ROWS(v)))):
            return result
        updated=list(result.state.vector);updated[1045:1097]=proof[1]
        pages._split_boss_row=proof
        result=replace(result,state=replace(result.state,vector=tuple(updated)))
        if (not f.done and w["in_battle"] and w["undecided"] and not w["over"] and w["input"]==1
                and not any(w[k] for k in ("card_queue","queue","end_queued","turn_ended","has_horn","has_specimen"))
                and f.policy_mask==f.supported_actions and not f.action_gaps
                and ordinary.checked_bindings(f,raw,e._source._env,{1},False)):
            pages.phase=ordinary.r3.phase.CLEAR
            result=replace(result,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        pages._current=result
        return result
    pages._publish=observed
    pages._poison_split=True
    return owner
