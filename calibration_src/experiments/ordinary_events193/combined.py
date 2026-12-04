"""Opt-in cross-check for the six event and four opening cases. The frozen release remains separately addressable."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from experiments.compact_transitions193 import DecisionEngine as ReleasedEngine,make_session as released
from experiments.episode_outcomes193.rollout import run_episode,summarize
from experiments.remaining_neow193.session import RemainingOpeningMixin,Session as OpeningVersion
from .session import ResourceEngine,EventSession

HERE=Path(__file__).resolve().parent
class CombinedEngine(RemainingOpeningMixin,ResourceEngine):
    pass
def make_session(backing=None):
    return OpeningVersion(EventSession(CombinedEngine() if backing is None else backing))
def play(seed):
    return run_episode(seed,engine_factory=CombinedEngine,wrap=make_session)
def audit():
    source=HERE.parent/'compact_transitions193/COHORT.json'
    archived=json.loads(source.read_bytes())['new']['runs']
    with ProcessPoolExecutor(max_workers=3) as pool:
        runs=list(pool.map(play,range(64),chunksize=2))
    preserved=0;changed=[];extended=[]
    for a,b in zip(archived,runs,strict=True):
        assert a['seed']==b.seed
        if b.actions[:len(a['actions'])]==a['actions']:
            preserved+=1
            if len(b.actions)>len(a['actions']):extended.append(b.seed)
        else:
            changed.append(b.seed)
    return dict(previous=sha256(source.read_bytes()).hexdigest(),unfrozen_rule_candidate=True,
                seeds_preserving_old_prefix=preserved,seeds_changing_prior_choice=changed,seeds_advancing=extended,
                summary=summarize(runs),runs=[asdict(r) for r in runs],uncertain_native_same_seed=True,training_eligible=False)
if __name__=='__main__':
    data=audit()
    (HERE/'DIAGNOSTIC.json').write_text(json.dumps(data,indent=2)+'\n')
    print(data['summary'],data['seeds_preserving_old_prefix'],data['seeds_advancing'])
