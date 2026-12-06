"""Continue signed historical decision caps with the same physical initial states and policy."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
from importlib import import_module
import json
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import campaign, fixed704, fixed_evidence


def play(task):
    edition, old, job = task
    module=import_module(edition)
    signature=module.interface_signature()
    span=len(old['actions'])+1

    def once():
        prefix=hashlib.sha256()
        frames=0

        class Prefix(fixed704.old.EndpointView):
            def observe(self,frame):
                nonlocal frames
                if frames<span:
                    prefix.update(fixed704.episode.fingerprint(frame))
                frames+=1
                return super().observe(frame)

        wrapped=SimpleNamespace(EndpointView=Prefix, play=fixed704.old.play)
        row=bind(fixed704.once,old=wrapped)(module,signature,dict(old,cap=16000),job)
        if row['actions'][:span-1]!=old['actions'] or frames<span or prefix.hexdigest()!=old['trace_sha256']:
            raise ValueError(f"Earlier actions or physical frames changed for {old['seed']}")
        return row,frames,prefix.hexdigest()

    first,frames,digest=once()
    second,frames2,digest2=once()
    if first!=second or (frames,digest)!=(frames2,digest2):
        raise ValueError('Independent continuation did not agree')
    if first['reason']=='cap':
        raise ValueError(f"Still running after 16000 moves: {old['seed']}")
    repeat=dict(matched=True,process_initial_words=second['process_rng']['process_initial_words'],trace_sha256=second['trace_sha256'])
    fixed_evidence.check_row(dict(first,repeat=repeat),job)
    return dict(seed=old['seed'],index=job['index'],old_actions=span-1,old_floor=old['engine_floor'],
                new_actions=len(first['actions']),new_floor=first['engine_floor'],outcome=first['reason'],page=first['page'],
                remaining_actions=first['actions'][span-1:],final_action_sha256=first['action_sha256'],
                matched_original_prefix_frames=span,original_prefix_trace_sha256=digest,final_frame_count=frames,
                final_frame_trace_sha256=first['trace_sha256'],process_rng=first['process_rng'],repeat=repeat,
                incomplete_action_sets=first['incomplete_action_sets'])


def run(edition, workers):
    signature=import_module(edition).interface_signature().metadata()
    folder=campaign.files.HERE/'regression'/signature['state_sha256']
    fixed=fixed_evidence.verify(campaign.files.HERE.parents[1],edition,signature)
    jobs=campaign.files.read(folder/'process-manifest.json')['jobs']
    with gzip.open(folder/'games.jsonl.gz','rt') as stream:
        capped=[(edition,row,jobs[i]) for i,line in enumerate(stream) if (row:=json.loads(line))['reason']=='cap']
    with ProcessPoolExecutor(workers) as pool:
        cases=list(pool.map(play,capped))
    record=dict(interface=signature,original_archive_sha256=fixed['archive_sha256'],process_registration_sha256=fixed['manifest_sha256'],
                naturally_completed=sum(case['outcome'] in fixed704.original.NATURAL for case in cases),cases=cases)
    campaign.files.write(folder/'CONTINUED_CAPS.json',record)
    print([(case['seed'],case['new_actions'],case['new_floor'],case['outcome']) for case in cases],flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('--edition',default=campaign.DEFAULT_EDITION)
    cli.add_argument('--workers',type=int,choices=range(1,5),default=2)
    args=cli.parse_args();run(args.edition,args.workers)
