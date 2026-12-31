import gzip,json
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round7.combat_rewards import survey,deep_candidate,verify
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
SIG='a9eccf6b325b54143198fe321089747a8a291746e4a0546a247b714bfcb72020'

def job(row):
 return _local_dependencies(verify.run,candidate=deep_candidate)(row)

if __name__=='__main__':
 src={r['seed']:r for r in survey.read(survey.HERE/'V10_FRONTIERS.json')}
 rows=[r for r in map(json.loads,gzip.open(survey.HERE.parent/'regression'/SIG/'games.jsonl.gz','rt')) if r['page']=='REWARD_UNVERIFIED' and src[r['seed']]['before'][3:6]==[9,1,5]]
 with ProcessPoolExecutor(max_workers=2) as pool:r=list(pool.map(job,rows,chunksize=3))
 out=dict(base=SIG,candidate=deep_candidate.interface_signature().state_sha256,from_stops=len(rows),reached=sum(q.get('reached',False) for q in r),full=sum(q.get('ended',False) and not q.get('unsupported') for q in r),cases=r)
 survey.write(survey.HERE/'V10_CLAIMS.json',out)
 print({k:v for k,v in out.items() if k!='cases'})
