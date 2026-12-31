"""Exercise the campaign worker, held-out row checker and a newly enabled real action after changing the signed parent."""

import argparse
from importlib import import_module
import json
from pathlib import Path
from types import SimpleNamespace

from .... import courier_process_sales as previous
from ....death_family.verify import to, step
from ....wall.verify import legal
from . import admission, campaign, geometry


def run(name):
    module=import_module(name)
    shape=geometry.describe(module.interface_signature())
    env=campaign.environment(name)
    if env['entry']!=name or env['interface']!=module.interface_signature().metadata():
        raise ValueError('A different edition was bound to the cohort')
    if (shape.width,shape.actions)!=(3439,224) or previous.interface_signature().state_sha256==module.interface_signature().state_sha256:
        raise ValueError('This check requires a new same-width signed edition')
    reference=campaign.files.read(campaign.files.RUNS/'discovery-courier-200-v70/manifest.json')
    job=reference['jobs'][0]
    index,data=campaign.worker(job,name,reference['cap'])
    row=json.loads(data)
    acts=admission.verify_episode(row,job,shape)
    if index!=job['index'] or not acts:
        raise ValueError('The new signed parent failed the real cohort/held-out checker')
    seed=3954898568915420294
    prefix=campaign.files.read(campaign.files.HERE/'development_pairs/remaining-v67'/f'{seed}.json')['actions']
    words=job['process_rng']['initial_words']
    def start(edition):
        public=SimpleNamespace(make_engine=lambda:edition.make_engine(process_words=words),make_session=edition.make_session)
        return to(public,seed,prefix)
    _,_,old=start(previous)
    _,session,frame=start(module)
    actions=legal(frame)
    if legal(old) or not actions or frame.action_gaps or len(frame.state.vector)!=3439:
        raise ValueError('Expected a new physical choice under the upgraded inner rules')
    after=step(session,frame,actions[0])
    if after.frame_id==frame.frame_id or session.process_record()['process_initial_words']!=words:
        raise ValueError('The new action did not advance the registered game')
    return dict(edition=name,inner_sha256=module.courier_parent_signature().state_sha256,
                outer_sha256=module.interface_signature().state_sha256,
                previous_outer_sha256=previous.interface_signature().state_sha256,width=shape.width,actions=shape.actions,
                resumed_policy_job=dict(seed=job['seed'],index=index,strategy=job['strategy'],outcome=row['reason'],floor=row['engine_floor'],
                                        inputs=len(row['actions']),full_repeat=row['determinism'],checked_acts=sorted(acts),process_rng=row['process_rng']),
                changed_physical_case=dict(seed=seed,original_actions=len(prefix),old_available=legal(old),new_available=actions,
                                           chosen=actions[0],after_page=after.page,after_available=legal(after)),
                signed_campaign=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--edition',default='experiments.sa_calibration_round7.settled_process_branches')
    result=run(p.parse_args().edition)
    campaign.files.write(Path(__file__).parent/'PARENT_COMPATIBILITY.json',result)
    print(result['resumed_policy_job']['outcome'],result['changed_physical_case'],flush=True)
