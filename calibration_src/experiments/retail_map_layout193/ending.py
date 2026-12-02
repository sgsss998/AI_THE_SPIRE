"""Recognize the original Act 4 route and expose one currently selectable destination."""
from dataclasses import replace
from experiments.visible_map_routes193.session import CHOICES,WING_BOOTS
from experiments.public_hand_fees.session import SUFFIX
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema

VERSION='+ending-map-visible-route-v1'
ROOM=schema()['enums']['Room']
HEART=schema()['enums']['MonsterEncounter']['THE_HEART']+1
END_ROOMS=tuple(ROOM[k]+1 for k in ('REST','SHOP','ELITE','BOSS'))
MAP=tuple(value for y in range(15) for x in range(7) for value in (
    (END_ROOMS[y],2 if y<3 else 0) if x==3 and y<4 else (0,0)))


def ending_exits(f):
    v=f.state.vector
    if (f.page!='DELEGATED' or f.done or v[4:8]!=(4,20,5,0) or v[12:16]!=(1,1,1,HEART)
            or v[1761]!=2 or WING_BOOTS in v[32:112:2]):
        return None
    if v[112:322]!=MAP or v[24:26]!=(-1,-1):
        raise InterfaceMismatch('Unrecognized public Ending map or unexpected burning elite')
    if v[10:12] not in ((-1,-1),(3,0),(3,1),(3,2)):
        return None
    target=END_ROOMS[int(v[11])+1]
    rows=(0,)*18 + (7,3,target,0,0,1) + (0,)*(384-24)
    if v[322:706]!=rows or v[1769] not in (1,7):
        raise InterfaceMismatch('The sole Ending route does not match the public node and choice')
    for action_mask in (f.supported_actions,f.policy_mask):
        if action_mask is not None and tuple(i for i in CHOICES if action_mask[i])!=(CHOICES[0],):
            raise InterfaceMismatch('Ending map actions differ from the single visible route')
    return (3,)


class EndingMapRoutesMixin:
    def _tag(self,f):
        f=super()._tag(f)
        columns=ending_exits(f)
        state=f.state;v=state.vector
        if columns is not None:
            if self._map_frame!=f.frame_id or self._columns not in (None,columns):
                raise InterfaceMismatch('Unbound Ending route')
            self._columns=columns
            v=v[:1769]+(len(columns),)+v[1770:]
        if not state.state_version.endswith(SUFFIX):
            raise InterfaceMismatch('Expected visible-cost policy state')
        return replace(f,state=replace(state,vector=v,state_version=state.state_version.removesuffix(SUFFIX)+VERSION+SUFFIX))


def make_session(engine=None):
    """Independent candidate with the same frozen public policy underneath."""
    from silent_env import silent_a20
    class EndingSession(EndingMapRoutesMixin,silent_a20.GoldPolicySession):
        pass
    source=silent_a20.PolicyEngine() if engine is None else engine
    if not isinstance(source,silent_a20.PolicyEngine):
        raise TypeError('Expected the frozen Silent A20 engine')
    return silent_a20.GoldMaskSession(silent_a20.bind_death_settlement(EndingSession(silent_a20.EventSession(source))))
