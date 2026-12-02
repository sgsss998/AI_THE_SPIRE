"""Capture the simulated top deck and each downstream physical destination during full original replay."""
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_emerald_comparison import compare as original
from ..registered_sentry_boundary.source import snapshot
from ...death_family.thief_rewards.observation.build import build
from ... import campaign

HERE=Path(__file__).resolve().parent
@lru_cache
def observer():
    with TemporaryDirectory() as t:return build(t,HERE/'current.cpp','_r7_chaos_current_card')
def archive(number):
    return HERE.parent.parent/'background_native/development'/f'random{number:02}'/'recording'
def run(number, comparator=original, output=HERE):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    folder=archive(number);journal=folder/'ACTIONS.jsonl';rows=[json.loads(x) for x in journal.read_text().splitlines()]
    hits={}
    for pos,r in enumerate(rows):
        g=r['before']['raw']['game_state'];cmd=r['command'].split()
        if cmd[:2]!=['potion','use'] or len(cmd)!=3 or g['potions'][int(cmd[2])]['id']!='DistilledChaos':continue
        for off,phase in ((0,'before'),(0,'after'),(2,'after')):
            s=rows[pos+off][phase];hits[(s['session'],s['sequence'])]=(r['index'],off,phase)
    frames={}
    def compose(previous):
        controls=previous.methods
        def build_checker(sig):
            parent=controls.make_comparator(sig)
            def check(e,f,s):
                value=parent(e,f,s);k=(s['session'],s['sequence'])
                if k in hits:
                    i,off,phase=hits[k];key=f'{i}/{off}/{phase}'
                    state=snapshot(e,f)
                    frames[key]=dict(piles=state['piles'][:3],exhaust=state['exhaust'],names=state['names'],actors=state['rows']['rows'],
                                     resources=state['resources'],rng=state['hidden'],legal=state['public'],page=f.page,gaps=f.action_gaps,
                                     current=list(observer().read(e._source._env)),external=s['raw_hash'])
                return value
            return check
        methods=SimpleNamespace(**dict(vars(controls),make_comparator=build_checker))
        return comparator.compose(SimpleNamespace(**dict(vars(previous),methods=methods)))
    assembled=bind(comparator.build,compose=compose)
    compare=bind(comparator.compare,build=assembled)
    result=compare(folder,number)
    assert len(rows)==result['original_inputs']==result['checked_original_inputs'] and result['journal_sha256']==campaign.sha(journal)
    assert frames and {f'{i}/{o}/{p}' for i,o,p in hits.values()}==set(frames)
    campaign.write(output/f'MODEL_{number}.json',dict(journal=campaign.sha(journal),signature=result['signature']['state_sha256'],checked=len(rows),states=frames,
                   original_findings=result['unbound_or_different']))
    print(number,len(rows),[(k,z['current'][:6]) for k,z in frames.items()],flush=True)
if __name__=='__main__':
    import argparse
    from importlib import import_module
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('numbers',type=int,nargs='+')
    parser.add_argument('--comparator',default=original.__name__)
    parser.add_argument('--output',type=Path,default=HERE)
    args=parser.parse_args()
    for n in args.numbers:run(n,import_module(args.comparator),args.output)
