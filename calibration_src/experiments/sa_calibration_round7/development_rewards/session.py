"""Original-tracked elite relics, coin chests, and both blocked purses with Ectoplasm."""
from pathlib import Path
import json
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.stolen_gold193.session import kernel,rows as raw_rows
from ..advanced_choices import rewards as access
from ..later_combat_rewards import session as later
from ..elite_claims import session as elites
from ..linked_loot.purse import Amounts,LooterLoot
from ..event_results import session as game
from ..reward_family import returned_gold as earned
from ..special_loot.session import SpecialLoot

counter=elites.COUNTERS|{game.relic_id(k):r['counter'] for k,r in json.loads(Path(__file__).with_name('RULES.json').read_text())['increment'].items()}
class Elite(elites.Elite):
    _physical=_local_dependencies(elites.base.EliteLoot._read,DROPS=set(counter))
    step=_local_dependencies(elites.Elite.step,COUNTERS=counter)

class BlockedAmounts(Amounts):
    def claim(self,index,core):
        provider=self.raw
        with core._lock,provider.backend._lock:
            before=provider.peek();self.without_gold(before);old=before.base;eid=81+index
            rows=raw_rows(old);r=rows.pop(index)
            require(r[:2]==(4,self.gold[index][0]) and game.relic_id('ECTOPLASM') in dict(game.relics(old)),'Wrong blocked purse')
            if len(self.gold)==2:
                source=provider.backend._current;d=source.choice_metadata['choices'][index]
                require(core is provider.delegate and source.frame_id==core._current.frame_id and d['legal'] and d['slot']==index
                        and d['sim_action']==eid and d['source_ref']['container']=='displayed_reward_actions','Stale purse binding')
                core._current=provider.backend._current=None
                require(kernel().claim(provider.backend._env,before.step_count,index,*[int(x) for x,_ in self.gold]),'Indexed gold claim failed')
                raw=provider.backend._capture();core._current=getattr(core,'project_captured',_model_frame)(raw);after=provider.peek()
            else:after=provider.step(eid)
            w=after.base
            require(after.step_count==before.step_count+1 and w[:322]==old[:322] and w[706:]==old[706:] and raw_rows(w)==rows
                    and after.relic_ids==before.relic_ids,'Ectoplasm must leave the entire wallet and unrelated rewards unchanged')
            self.gold.pop(index)
            return self.without_gold(after)
class NoGold(later.Recovered):
    __init__=_local_dependencies(later.Recovered.__init__,Amounts=BlockedAmounts)

def allowed(v):
    ids={k for k,_ in game.relics(v)}
    return later.combat.ECTO in ids and 0<len(ids)==v[23]<40 and ids-{later.combat.ECTO}<=later.KNOWN and not ids&(later.SCOPE_EXCEPTIONS-{later.combat.ECTO})
ending=_local_dependencies(later.combat.ended,inventory=allowed)
owed=_local_dependencies(earned.earned,held=allowed)
class DevelopmentMixin:
    def _capture(self,source):
        old=self._prior;seen=getattr(self,'_pickup_purses',None);f=super()._capture(source)
        if f.page!='REWARD_UNVERIFIED' or self._reward is not None or source.done or not old:return f
        env=self._provider.backend._env
        try:
            if access.treasure.opened(old,source):
                self._reward=access.Chest(self._provider,self._delegate)
            elif ending(old,source):
                n=owed(old,source,seen,env)
                if not n:return f
                self._reward=NoGold(self._provider,self._delegate,n)
            else:
                v,w=old.state.vector,source.state.vector
                if (old.engine_steps+1!=source.engine_steps or w[0]<=0 or v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0)
                        or v[3:6]!=w[3:6] or game.deck(v)!=game.deck(w) or list(dict(game.relics(v)))!=list(dict(game.relics(w)))):return f
                tested=Elite(self._provider,self._delegate)
                aid=tested.relic_control
                if aid is None:return f
                op,idx=tested.choices[aid];require(op=='relic','Wrong elite physical receipt')
                r=tested.rows[idx];trial=env.clone()
                if not trial.is_valid(81+idx) or not trial.step(81+idx):return f
                result=tuple(trial.observe())
                require(result[:6]==w[:6] and result[10:23]==w[10:23] and result[24:26]==w[24:26]
                        and game.relics(result)==game.relics(w)+((r[1],counter[r[1]]),) and game.deck(result)==game.deck(w),
                        'Original elite acquisition has another effect')
                self._reward=tested
        except Unsupported:return f
        return super()._capture(source)

def project(f,e):
    return _p(elites.project(f,e),e)
_p=_local_dependencies(access.project,SOURCES=access.SOURCES+(NoGold,))
