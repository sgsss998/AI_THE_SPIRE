"""Publish cleared powers for verified casualties after a completed enemy turn and a new player decision."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema
from ....bonfire_offerings import Session
from ....death_family import session as physics
from ....opening_inventory import version

TAG = '+settled-enemy-turn-corpse-powers-v1'
PATH = 'development_pairs/natural_act_four/corpse_observation/candidate.py'
# Each species here has been observed with a cleared, permanently gone body on a new player turn.
NAMES = {'BRONZE_ORB','SPIKER','EXPLODER','JAW_WORM','CULTIST'}
IDS = {physics.MONSTERS[name]+1 for name in NAMES}
BASES = tuple(range(993,1253,52))


def settled_end_turn_effect(old, new, start):
    poison = physics.STATUS['POISON']
    blast = physics.STATUS['CORPSE_EXPLOSION']
    if old[start+poison] >= old[start+1] > 0:
        return True
    # Exploder reports UNKNOWN only for the final explosion. Its regular move is a single attack.
    if old[start] == physics.MONSTERS['EXPLODER']+1 and old[start+7] == schema()['enums']['Intent']['UNKNOWN']+1:
        return True
    # Both Cultists must have physically fallen after a lethal poison tick triggered a corpse explosion.
    if old[start] != physics.MONSTERS['CULTIST']+1:
        return False
    return any(i != start and old[i] == old[start] and not new[i+1] and old[i+poison] >= old[i+1] > 0
               and old[i+blast] * old[i+2] >= old[start+1] + old[start+3] for i in BASES)


def clearable(before, action, after, observe):
    if before is None or before.done or after.done or action != 170:return ()
    old,v=before.state.vector,after.state.vector
    if not old[7] or not v[7] or old[3:8] != v[3:8] or v[902] != old[902]+1:return ()
    possible=[j for j,i in enumerate(BASES) if v[i] in IDS and old[i]==v[i] and old[i+1]>0 and old[i+6] and not old[i+5]
              and not v[i+1] and v[i+4:i+10]==(1,0,0,0,0,0) and any(v[i+10:i+52]) and settled_end_turn_effect(old,v,i)]
    if not possible:return ()
    w=observe()
    if (w['steps']!=after.engine_steps or not w['in_battle'] or not w['undecided'] or w['over'] or w['input']!=1 or
            any(w[k] for k in ('queue','card_queue','turn_ended','end_queued','has_specimen','has_horn')) or not w['alive']):return ()
    if w['physical_order']!=list(range(len(w['rows']))):return ()
    confirmed=[]
    for j in possible:
        if j>=len(w['rows']):continue
        m=w['rows'][j];i=BASES[j]
        if m['id'] not in NAMES or physics.MONSTERS[m['id']]+1!=v[i] or (m['hp'],m['max'],m['block'])!=v[i+1:i+4]:continue
        if any(m[k] for k in ('hp','half_dead','targetable','escaping','will_escape')):continue
        if any(m['powers'].get(name,0)!=v[i+offset] for name,offset in physics.STATUS.items()):continue
        confirmed.append(i)
    return tuple(confirmed)


def wrap(parent):
    base=parent.interface_signature()
    if base.observation_dimension not in (3652,3657) or base.actions!=224:raise InterfaceMismatch('Unknown combat row layout')

    class Public(Session):
        def project(self,f):
            self.latest=replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
            return self.latest

        def step(self,action,*,frame_id,action_version):
            with self._lock:
                before=getattr(self,'latest',None)
                f=self.delegate.step(action,frame_id=frame_id,action_version=action_version)
                slots=clearable(before,action,f,lambda:physics.r3.ordinary.observer().inspect(self.engine._source._env))
                if slots:
                    v=list(f.state.vector)
                    for i in slots:v[i+10:i+52]=[0]*42
                    f=replace(f,state=replace(f.state,vector=tuple(v)))
                return self.project(f)

    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)

    def strip(frame):
        tag=frame.state.state_version
        if not tag.endswith(TAG):raise InterfaceMismatch('Unexpected corpse observation version')
        return replace(frame,state=replace(frame.state,state_version=tag.removesuffix(TAG)))

    @lru_cache(maxsize=1)
    def signature():return version(base,make_session,TAG,(PATH,))
    def transition(b,a,f):return parent.checks.audit_transition(strip(b),a,strip(f))
    return SimpleNamespace(make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,
                           checks=SimpleNamespace(audit_frame=lambda f: parent.checks.audit_frame(strip(f)),audit_transition=transition),
                           __file__=__file__,__name__=parent.__name__+'.settled_corpse_powers')
