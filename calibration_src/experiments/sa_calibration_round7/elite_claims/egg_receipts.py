from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round6.reference import write,read
from . import survey,discover,verify
if __name__=='__main__':
    found=read(survey.HERE/'EGG_SEARCH.json')['eggs'];seeds={r['seed'] for r in found}
    with ProcessPoolExecutor(2) as pool:
        cases=list(pool.map(verify.run,[j for j in discover.additional() if j[1]['seed'] in seeds]))
    write(survey.HERE/'EGG_RECEIPTS.json',dict(found=found,cases=cases))
    print([(r['seed'],len(r['routes'])) for r in cases if r])
