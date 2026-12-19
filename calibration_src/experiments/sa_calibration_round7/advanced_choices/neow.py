"""The final Neow dialog with two settled card transformations and an empty belt."""
from dataclasses import replace
from experiments.grid_sources193.session import NEOW

def project(f,e):
    if f.page!='NEOW_TRANSFORM_LEAVE' or f.action_gaps!=('neow_transform_optional_inputs_unverified',):return f
    t=getattr(e,'_transform',None)
    if not t or not (held:=t.get('map')) or held.done:return f
    v=f.state.vector;raw=e._raw;w=held.state.vector
    if (e._source._current is not raw or not raw or e._source._env.steps!=f.engine_steps or f.engine_steps!=held.engine_steps
            or raw.engine_steps!=f.engine_steps or v[3:10]!=(0,1,20,1,0,10,NEOW) or w[6]!=5 or v[26:29]!=(0,0,0)
            or v[16:22]!=(2,0,0,0,0,0) or v[322:706]!=(8,0,0,0,0,1)+(0,)*378 or v[1769]!=1
            or v[2968:2970]!=(2,1) or v[:6]!=w[:6] or v[16:112]!=w[16:112] or v[706:898]!=w[706:898]
            or t['first'] is None or tuple(x[2] for x in t['cards'])!=tuple(range(1,13))
            or {i for i,on in enumerate(f.supported_actions) if on}!={110}):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
