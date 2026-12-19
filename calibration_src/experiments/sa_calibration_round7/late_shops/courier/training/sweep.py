from collections import Counter
from pathlib import Path
from experiments.sa_calibration_round6.reference import read,write
from ....wall.verify import step,legal
from ... import survey
from ...remaining_goods import current
from .candidate import wrap
HERE=Path(__file__).parent
def main():
    results=[];archive={r['seed']:r for r in survey.all_gap_rows('discovery-late-10000-v39')}
    edition=wrap(current)
    for g in read(survey.HERE/'remaining_goods/COHORT.json')['games']:
        for q in g['shops']:
            if q['complete'] or 'THE_COURIER' not in q['held']:continue
            for offer in q['missing']:
                if offer['kind']!=1 or offer['slot']>=5:continue
                engine=edition.make_engine();sess=edition.make_session(engine);f=sess.reset(g['seed'])
                record=dict(seed=g['seed'],step=q['step'],slot=offer['slot'],action=offer['action'])
                for i,a in enumerate(archive[g['seed']]['actions'][:q['step']]):
                    if a not in legal(f):record['different_old_prefix']=i;break
                    f=step(sess,f,a)
                if 'different_old_prefix' not in record and f.page=='SHOP_SCREEN' and offer['action'] in legal(f):
                    out=step(sess,f,offer['action']);ledger=sess.process_record()
                    if ledger['purchases']:
                        receipt=ledger['purchases'][-1];assert receipt['physical_slot']==offer['slot'] and receipt['price']==offer['price']
                        record.update(bought=True,episode=ledger)
                    else:record.update(bought=False,reason='taken by another handler')
                else:record['bought']=False
                results.append(record)
            write(HERE/'SWEEP.json',results)
    print(len(results),sum(r['bought'] for r in results),flush=True)
if __name__=='__main__':main()
