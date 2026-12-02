from pathlib import Path
import gzip,json
from ..following_combat.capture import step
from ..following_combat.session import decision_pages
from ..registered_combat_and_merchant_gifts import edition as base
from ..registered_enemy_exits.session import CURL
from ..registered_ordinary_lethal.causal import horn
from .native import HERE
from ..registered_looter_terminal.audit import read_packed

def run():
    result=read_packed(HERE.parent/'registered_combat_and_merchant_gifts/originals/19.json.gz');e=base.make_engine();s=base.make_session(e);pages=decision_pages(s);f=s.reset(result['seed']);samples=[]
    for r in result['rows'][:154]:
        a=r['public_action']
        if a is not None:f=step(s,f,a)
        if r['index']>=149:
            raw=e._raw
            w=horn.family.r3.ordinary.observer().inspect(e._source._env)
            samples.append(dict(index=r['index'],a=a,action=pages._last_action,page=f.page,inner=pages._current.page,source=pages._source.page,
                      before_raw=raw.engine_steps,steps=f.engine_steps,world=w,shown=[z[CURL] for z in horn.family.r3.ordinary.rows(f.state.vector)],
                      selected=raw.choice_metadata['selection'],hand_order=str(raw.hand_order),
                      bindings=[str(b) for b in raw.bindings if f.supported_actions[b.policy_id]]))
    (HERE/'BASELINE_ENGINE.json').write_text(json.dumps(samples,indent=1,default=str))
    print([(x['index'],x['a'],x['world']['queue'],x['shown'],x['steps'],x['page'],x['action']) for x in samples],flush=True)
if __name__=='__main__':run()
