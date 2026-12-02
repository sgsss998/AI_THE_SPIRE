"""Retain the existing strict deaths; for verified ordinary pairs, restore their unmodified public decision."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from experiments.runtime_death_boundary import session as old

HERE=Path(__file__).resolve().parent
PIN='082cb915c14ae90bb8a8572ad58a88fb13e89a3c3f45284cb3864fd825a1ae57'
BUILD=HERE/'build/17b674ca-fe1b-468c-9223-31d46aaabca4/BUILD.json'
SUFFIX='+ordinary-zero-power-death-v1'

@lru_cache(maxsize=1)
def observer():return old.load_extension(BUILD,PIN)

class SettledSession(old.SettledSession):
    def _publish(self,f):
        o=super()._publish(f)
        if self.phase==old.UNKNOWN and self._allow(f):
            self.phase=old.CLEAR
            o=replace(o,policy_mask=f.policy_mask,supported_actions=f.supported_actions,action_gaps=f.action_gaps)
        version=o.state.state_version.removesuffix(old.SUFFIX)+SUFFIX+old.SUFFIX
        self._current=replace(o,state=replace(o.state,state_version=version))
        return self._current

    def _allow(self,f):
        src=self._backing._source;raw=src._current;base=self._backing._current;v=f.state.vector
        if (f.done or f.page!='DELEGATED' or raw is None or raw is not self._backing._raw or base.page!=f.page
            or base.state.vector!=v or raw.engine_steps!=f.engine_steps or base.engine_steps!=f.engine_steps
            or not v[7] or not any(f.supported_actions)):return False
        start=old.START;width=old.WIDTH
        enemies=[v[start+j*width:start+(j+1)*width] for j in range(5)]
        if (not enemies[0][0] or not enemies[1][0] or any(x[0] for x in enemies[2:])
            or tuple(raw.raw_base[start:start+5*width])!=v[start:start+5*width]):return False
        corpses=[i for i,x in enumerate(enemies[:2]) if x[4] or x[5]]
        if len(corpses)!=1:return False
        j,=corpses;x=enemies[j];living=enemies[1-j]
        if (x[1]!=0 or x[4]!=1 or x[5]!=0 or x[6]!=0 or any(x[7:]) or living[6]!=1
            or any((f.supported_actions[k] or (f.policy_mask is not None and f.policy_mask[k])) for k in (*range(10+10*j,20+10*j),*range(75+5*j,80+5*j)))):
            return False
        a,b=enemies[:2]
        return observer().settled(src._env,f.engine_steps,j,*(int(z) for z in (a[0],b[0],a[1],b[1],a[2],b[2])))
