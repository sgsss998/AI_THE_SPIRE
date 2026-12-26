from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import verify,latest

V14=next((verify.FIXED.parents[1]).glob('505ff29a1*'))/'games.jsonl.gz'
seeds=(2000023,5000056,9000035,17000016,3000026,4000035,9000060,3000017,4000050,5000043,6000019)


def job(seed):
    reach=_local_dependencies(verify.reach,candidate=latest,FIXED=V14)
    case=_local_dependencies(verify.scenario,reach=reach)
    if seed in seeds[:2]:return [case(seed,i,False) for i in (0,1)]
    if seed in seeds[2:4]:return [case(seed,0,i) for i in (False,True)]
    return [case(seed,0,False)]


if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:res=sum(pool.map(job,seeds),[])
    verify.write(verify.HERE/'V14_CLAIMS.json',dict(signature=latest.interface_signature().state_sha256,
                fixed=verify.sha(V14),seeds=seeds,cases=res))
    print(len(seeds),len(res))
