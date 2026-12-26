"""Publish settled ordinary corpse powers and carry settlement through an explicit discard choice."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from experiments.ordinary_death193.session import SettledSession as Previous
from experiments.runtime_death_boundary import session as old
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/3d6c1389-52b5-40a4-a43d-39d8236d045a/BUILD.json'
PIN='8eec0917c0437c75471c45b51a2db5488bb6a51e6c203d5f519d5023872ad760'
SUFFIX='+ordinary-death-settlement-and-discard-v1'
POISON, STRENGTH, WEAK, CURL_UP=18,21,23,27
LOUSES={old.IDS['RED_LOUSE']+1,old.IDS['GREEN_LOUSE']+1}
STRIKE=schema()['enums']['CardId']['STRIKE_GREEN']+1

@lru_cache(maxsize=1)
def observer():
    return old.load_extension(BUILD,PIN)

class SettledSession(Previous):
    def __init__(self,delegate=None,backing=None):
        super().__init__(delegate=delegate,backing=backing)
        self._clear_memory()

    def _clear_memory(self):
        self._mark=self._curl=self._last_action=None

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._clear_memory()
            return super().reset(seed,ascension=ascension,final_act=final_act)

    def reset_fixture(self,request):
        with self._lock:
            self._clear_memory()
            return super().reset_fixture(request)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            try:
                self._last_action=action_id
                return super().step(action_id,frame_id=frame_id,action_version=action_version)
            finally:
                self._last_action=None

    def _inspect(self,f):
        src=self._backing._source
        raw=src._current
        base=self._backing._current
        v=f.state.vector
        if (f.done or f.page!='DELEGATED' or raw is None or raw is not self._backing._raw or base.page!=f.page
                or base.state.vector!=v or raw.engine_steps!=f.engine_steps or base.engine_steps!=f.engine_steps
                or not v[7] or not any(f.supported_actions)):return None
        start,width=old.START,old.WIDTH
        rows=[v[start+i*width:start+(i+1)*width] for i in range(5)]
        if (not rows[0][0] or not rows[1][0] or any(row[0] for row in rows[2:])
                or tuple(raw.raw_base[start:start+5*width])!=v[start:start+5*width]):return None
        dead=[i for i,row in enumerate(rows[:2]) if row[4] or row[5]]
        if len(dead)!=1:return None
        slot,=dead
        victim,alive=rows[slot],rows[1-slot]
        if (victim[1]!=0 or victim[4:10]!=(1,0,0,0,0,0) or alive[6]!=1 or victim[POISON]!=0
                or any(x for k,x in enumerate(victim[10:],10) if k not in (STRENGTH,WEAK))):return None
        dead_targets=(*range(10+slot*10,20+slot*10),*range(75+slot*5,80+slot*5))
        if any(f.supported_actions[a] or (f.policy_mask is not None and f.policy_mask[a]) for a in dead_targets):return None
        a,b=rows[:2]
        args=(a[0],b[0],a[1],b[1],a[2],b[2],victim[POISON],victim[STRENGTH],victim[WEAK])
        mode=observer().boundary(src._env,f.engine_steps,slot,*map(int,args))
        mark=(id(src._env),v[3],v[4],a[0],a[2],b[0],b[2],slot)
        if mode==2:
            select=raw.choice_metadata.get('selection',{})
            if (select.get('task_name')!='DISCARD' or not select.get('combat_select_active') or select.get('pick_count')!=1
                    or select.get('can_pick_zero') is not False or select.get('can_pick_any_number') is not False
                    or self._mark!=mark):return None
        return (mark,mode,victim) if mode else None

    def _lethal_curl_up(self,previous,f,slot):
        if previous is None or not isinstance(self._last_action,int):return False
        a=self._last_action
        if not 10+10*slot<=a<20+10*slot:return False
        oldv,v=previous.state.vector,f.state.vector
        start=old.START+old.WIDTH*slot
        before=oldv[start:start+old.WIDTH];after=v[start:start+old.WIDTH]
        return (v[3:5]==oldv[3:5] and before[0] in LOUSES and oldv[1253+6*(a%10)]==STRIKE
                and before[0]==after[0] and before[2]==after[2] and before[1]>0 and before[3]==0
                and before[6]==1 and before[CURL_UP]>0 and after[1]==0 and after[3]==before[CURL_UP] and after[CURL_UP]==0)

    def _publish(self,f):
        previous=self._source
        o=super()._publish(f)
        parts=self._inspect(f) if self.phase in (old.UNKNOWN,old.CLEAR) else None
        if parts is None:
            self._mark=self._curl=None
        else:
            mark,mode,victim=parts
            slot=mark[-1]
            start=old.START+slot*old.WIDTH
            v=list(f.state.vector)
            if self._lethal_curl_up(previous,f,slot):self._curl=mark
            if self._curl==mark:
                v[start+3]=0
            elif victim[3]>0:
                # This corpse could have kept real block (e.g. poison bypasses block).
                # Without a witnessed cause we cannot make a new assertion about it.
                self._mark=self._curl=None
                v=None
            if v is not None:
                for relative in (STRENGTH,WEAK):
                    v[start+relative]=0
                self._mark=mark
                self.phase=old.CLEAR
                o=replace(o,state=replace(o.state,vector=tuple(v)),policy_mask=f.policy_mask,
                          supported_actions=f.supported_actions,action_gaps=f.action_gaps)
        version=o.state.state_version.removesuffix(old.SUFFIX)+SUFFIX+old.SUFFIX
        self._current=replace(o,state=replace(o.state,state_version=version))
        return self._current
