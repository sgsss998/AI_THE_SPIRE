"""Pair each completed native branch once at the current signature in a single simulator process."""
import sys,time,traceback
from . import source,edition,paired

def run(watch=False):
    sig=edition.interface_signature().state_sha256;folder=source.HERE/'replays'/sig
    checked=set();failures={}
    while True:
        papers=[p for pattern in ('RETAIL_*.json','FAST_*.json','CAUSAL_FUNGI.json','DELAY_FUNGI_*.json') for p in source.HERE.glob(pattern)]
        for p in sorted(papers):
            if p in checked:continue
            checked.add(p);proof=folder/('PAIR_'+p.name)
            if proof.exists() and source.files.read(proof)['original']==source.files.sha(p):continue
            try:paired.one(p)
            except Exception:failures[p.name]=traceback.format_exc();print('FAILED',p.name,failures[p.name][-550:],flush=True)
        if not watch or len(checked)>=40:break
        time.sleep(5)
    if failures:raise AssertionError(failures)
if __name__=='__main__':run('watch' in sys.argv)
