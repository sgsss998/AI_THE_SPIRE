"""Resolve a struck Angry gremlin, a Metallicize sentry and a previously settled Forethought picker."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..combat_edges import session as split_children
from ..combat_edges.last_stops.choices import session as choices
from ..combat_edges.campaign_stops import enemy_turn
from ..death_family import session as family

GREMLIN = family.MONSTERS["MAD_GREMLIN"]+1
SENTRY = family.MONSTERS["SENTRY"]+1
ANGRY, STRENGTH, METAL = (family.STATUS[k] for k in ("ANGRY","STRENGTH","METALLICIZE"))
VALID = _local_dependencies(family.casualties,RESIDUAL=family.RESIDUAL|{"ANGRY","METALLICIZE"})


def attach(owner):
    node = owner
    while not isinstance(node,family.r3.TransitionSession):
        node = next((vars(node)[k] for k in ("delegate","base","owner") if k in vars(node)),None)
        if node is None:
            raise family.r3.InterfaceMismatch("Missing combat settlement")
    pages = node.pages
    previous = pages._publish
    if pages._source is not None or getattr(pages,"_r7_power_deaths",False):
        raise family.r3.InterfaceMismatch("Attach once before combat")
    proofs = {}

    def resolve(f):
        nonlocal proofs
        before = pages._source
        action = getattr(pages,"_last_action",None)
        out = previous(f)
        v = f.state.vector
        if (before is None or f.done or v[5:8]!=(20,9,1) or before.state.vector[3:8]!=v[3:8]
                or f.page not in ("DELEGATED",choices.HAND_PAGE)):
            proofs = {}
            return out
        raw = pages._backing._raw
        if (raw is not pages._backing._source._current or raw.engine_steps!=f.engine_steps
                or raw.raw_base[993:1253]!=v[993:1253] or pages._source is not f):
            return out
        dead = [i for i in range(5) if v[993+52*i] and v[994+52*i]==0 and v[997+52*i]]
        if not dead:
            proofs = {}
            return out
        a = before.state.vector
        for j in dead:
            pos = 993+52*j
            if v[pos]==GREMLIN and a[pos+1]>0:
                r = enemy_turn.receipt(a,v,pos,j,action,None)
                if (r is None and isinstance(action,int) and 10<=action<60 and action//10-1==j
                        and a[1253+6*(action%10)]==enemy_turn.STRIKE and a[pos]==v[pos]
                        and a[pos+2]==v[pos+2] and a[pos+3]==0 and a[902]==v[902]
                        and a[pos+ANGRY]==v[pos+ANGRY]>0 and v[pos+STRENGTH]==a[pos+STRENGTH]+a[pos+ANGRY]):
                    r = ("angry",int(v[902]),int(a[pos+STRENGTH]))
                if r and r[0]=="angry":
                    proofs[j] = r
        has_metal = any(v[993+52*j]==SENTRY and v[993+52*j+METAL]>0 for j in dead)
        modal = f.page==choices.HAND_PAGE
        if not (has_metal or proofs or modal):
            return out
        env = pages._backing._source._env
        w = family.r3.ordinary.observer().inspect(env)
        separated = split_children.casualties(f,w) if modal else VALID(f,w)
        if not separated or separated[1] or set(separated[0])!=set(dead):
            return out
        for j in dead:
            powers = w["rows"][j]["powers"]
            if ("ANGRY" in powers and (v[993+52*j]!=GREMLIN or j not in proofs)
                    or "METALLICIZE" in powers and v[993+52*j]!=SENTRY):
                return out
        if modal:
            menu = getattr(pages._backing,"_remaining_menu",None)
            if (menu is None or menu.raw is not raw or menu.task!="FORETHOUGHT" or menu.layout is None
                    or menu.objects!=choices.cards(pages._backing) or w["input"]!=2 or w["queue"]!=1
                    or any(a[994+52*j]!=0 for j in dead) or any(v[17:22])):
                return out
        elif (w["input"]!=1 or w["queue"] or not family.checked_bindings(f,raw,env,set(dead),False)):
            return out
        if f.action_gaps or f.policy_mask!=f.supported_actions:
            return out
        values = list(out.state.vector)
        for j in dead:
            i = 993+52*j
            record = proofs.get(j)
            if record and record[1]==v[902]:
                values[i+STRENGTH] = record[2]
            elif a[i+1]==0:
                values[i+10:i+52] = [0]*42
        pages.phase = family.r3.phase.CLEAR
        pages._current = replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                                 policy_mask=f.supported_actions,action_gaps=())
        return pages._current

    pages._publish = resolve
    pages._r7_power_deaths = True
    return owner
