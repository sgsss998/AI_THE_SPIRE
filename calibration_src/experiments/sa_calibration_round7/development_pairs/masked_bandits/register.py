"""Rebuild an immutable SQLite reader from 59 closed shard files; the live progress database is never opened."""
from collections import Counter
from hashlib import sha256
import gzip,json,sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def digest(p):return sha256(p.read_bytes()).hexdigest()
def registered():
    path=ROOT/'runs/discovery-mix-10000-process-v80'
    archived=[path/f'shard-{j:04d}.jsonl.gz' for j in range(59)]
    jobs=json.loads((path/'manifest.json').read_text())['jobs']
    historic=ROOT/'development_pairs/v78/previously_flagged'
    old=json.loads((historic/'RESULT.json').read_text())['remaining'];assert len(old)==503
    source=ROOT/'development_pairs/death_causes';old_roster=json.loads((source/'GROUPS.json').read_text())['groups']['masked_bandits']
    with TemporaryDirectory() as t:
        db=Path(t)/'closed.db'
        with sqlite3.connect(db) as w:
            w.execute('create table cases(idx integer primary key,seed text,reason text,roster text,floor integer,actions text,job text)')
            for file in archived:
                with gzip.open(file,'rt') as rows:
                    for line in rows:
                        row=json.loads(line);stop=row.get('stop') or {};frame=stop.get('after') or stop.get('before') or {}
                        v=dict(frame.get('state_nonzero',[]));ids=[int(v[i]) for i in range(993,1253,52) if i in v]
                        job=jobs[w.execute('select ifnull(max(idx)+1,0) from cases').fetchone()[0]]
                        assert (job['seed'],job['strategy'])==(row['seed'],row['strategy'])
                        w.execute('insert into cases values(?,?,?,?,?,?,?)',(job['index'],str(row['seed']),row['reason'],json.dumps(ids),
                                   row['engine_floor'],json.dumps(row['actions']) if ids==[37,42,6] else None,json.dumps(job)))
        with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as r:
            total=r.execute('select count(*) from cases').fetchone()[0];assert total==5900
            totals=dict(r.execute('select reason,count(*) from cases group by reason'))
            found=r.execute('select idx,seed,floor,actions,job from cases where roster=? order by idx',('[37, 42, 6]',)).fetchall()
        out={int(seed):dict(seed=int(seed),index=i,floor=floor,prefix=json.loads(actions),job=json.loads(j),source=['v80']) for i,seed,floor,actions,j in found}
    old_cases=[]
    for q in old_roster:
        if q['index'] not in old:continue
        f=source/'cases'/f"{q['index']}.json";case=json.loads(f.read_bytes())
        old_cases.append(dict(index=q['index'],seed=q['seed'],prior=digest(f)))
        if q['seed'] in out:
            # Prefer the current shard if new choices shifted the prior path.
            out[q['seed']]['source'].append('old503')
        else:out[q['seed']]=dict(seed=q['seed'],index=q['index'],floor=case['floor'],prefix=case['prefix'],job=case['job'],source=['old503'])
    other=[]
    for f in sorted((source/'cases').glob('*.json')):
        if int(f.stem) not in old:continue
        t=json.loads(f.read_bytes());physical=t['last_after']['rows']['rows']
        if [m['id'] for m in physical]==['POINTY','ROMEO','BEAR'] and t['primary']!='masked_bandits':
            other.append(dict(index=t['index'],seed=t['seed'],older_boundary=t['primary'],old_ordinal=len(t['prefix']),source=digest(f)))
    data=dict(old_other_boundary_same_encounter=other,shards={p.name:digest(p) for p in archived},partition=[0,5899],total=total,totals=totals,v80=len(found),old_batch=503,
            confirmed_old_entries=old_cases,old_register=digest(historic/'RESULT.json'),distinct=len(out),cases=list(out.values()))
    (HERE/'REGISTERED.json').write_text(json.dumps(data,indent=2)+'\n')
    print('registered',total,len(found),len(old_cases),len(out))
if __name__=='__main__':registered()
