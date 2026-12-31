from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from experiments.sa_calibration_round6.reference import read,write,sha
from .. import survey,development
from . import current

def run():
    cohorts=('discovery-mix-1000-v54','discovery-300-v56','discovery-mix-10000-v57')
    jobs=[];sources={}
    for label in cohorts:
        root=survey.HERE.parent/'runs'/label;batch=read(root/'manifest.json')['environment']['entry']
        shards=sorted(root.glob('shard-*.jsonl.gz'))
        for row in survey.all_gap_rows(label):
            for entry in (batch,current.__name__):jobs.append((row,label,entry))
        sources[label]={p.name:sha(p) for p in shards}
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(development.inspect,jobs))
    for before,new in zip(out[::2],out[1::2]):
        assert before['seed']==new['seed']
    result=dict(sources=sources,replays=out)
    write(survey.HERE/'payment/LATEST_MIXED.json',result)
    print([(k,len([q for q in out[1::2] if q['cohort']==k]),sum(not c['complete'] for q in out[1::2] if q['cohort']==k for c in q['shops'])) for k in cohorts])
if __name__=='__main__':run()
