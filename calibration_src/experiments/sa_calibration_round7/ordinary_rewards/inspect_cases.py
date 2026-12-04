"""Inspect an actual encounter from the signed historical regression or a frozen development trace."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
import gzip,json,sqlite3
from .. import campaign
from ..death_family.verify import to
from ..wall.verify import legal
from ..shop_range.audit import REL,POT
from ..development_rewards.encounters.session import enemy_receipt

def histories():
    for result in (campaign.HERE/'regression').glob('*/RESULT.json'):
        if campaign.read(result)['edition'].endswith('timed_fires'):
            with gzip.open(result.parent/'games.jsonl.gz') as stream:
                yield from (json.loads(s) for s in stream)
    for name in ('discovery-mix-10000-v57','discovery-mix-1000-v54'):
        with sqlite3.connect('file:'+str(campaign.RUNS/name/'progress.sqlite3')+'?mode=ro',uri=True) as db:
            data=db.execute('select data from episodes').fetchall()
        yield from (json.loads(s) for s, in data)

def inspect(edition,seeds):
    targets=set(seeds)
    for row in histories():
        if row['seed'] not in targets:continue
        targets.remove(row['seed'])
        if isinstance(row['actions'],int):raise ValueError('Expected original action journal')
        engine,session,f=to(edition,row['seed'],row['actions'])
        src=engine._source;v=f.state.vector
        print(row['seed'],f.page,legal(f),v[:30],flush=True)
        print('relics',[(REL.get(int(i)),n) for i,n in zip(v[32:112:2],v[33:112:2]) if i],
              'belt',[POT.get(int(i)) for i in v[17:22] if i],flush=True)
        print('physical',[(b.policy_id,b.simulator_id,b.operation) for b in engine._raw.bindings],
              'rows',[(r['kind_name'],r['parameters']) for r in src._current.choice_metadata['choices']],
              'carry_event',getattr(engine._inner.delegate,'_carry_event',None),flush=True)
        try:print('actors',enemy_receipt(src._env,f.engine_steps),flush=True)
        except (ValueError,RuntimeError):pass
        if not targets:return

if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('edition');parser.add_argument('seed',type=int,nargs='+')
    args=parser.parse_args();inspect(import_module(args.edition),args.seed)
