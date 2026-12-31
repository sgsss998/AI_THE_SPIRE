from .capture import OUT,JOB
import json
from experiments.sa_calibration_round7.development_pairs.registered_crown_bowl_claim import edition
from experiments.sa_calibration_round7.development_pairs.following_combat.capture import replay,step
from experiments.sa_calibration_round7.event_results import session as game
def snap(f,e):
 v=f.state.vector;return dict(page=f.page,legal=[i for i,x in enumerate(f.supported_actions) if x],gaps=f.action_gaps,hp=v[0],max=v[1],gold=v[2],
                             deck=[[e._source._backend.CARD_IDS[int(c)-1],int(u)] for c,u in game.deck(v)],vrows=[list(v[k:k+6]) for k in range(322,355,6) if v[k]],held=game.relics(v))
def run():
 p=json.loads((OUT/'INPUTS.json').read_bytes())
 e,s,f=replay(edition,JOB,p['recorded_prefix'])
 for action in [None,110,110]:
  if action:f=step(s,f,action)
  sh=snap(f,e)
  print(type(e._inner.delegate._reward).__name__,{k:z for k,z in sh.items() if k!='deck'},flush=True)
if __name__=='__main__':run()
