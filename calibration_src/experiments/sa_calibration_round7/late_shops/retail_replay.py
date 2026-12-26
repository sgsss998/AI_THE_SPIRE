from collections import Counter
from experiments.sa_calibration_round6.reference import read,write,sha
from ..background_native import after_boss
from . import candidate,survey
def main():
    folder=survey.HERE.parent/'background_native/development/random03'
    prior=read(folder/'replays/v52/COMPARISON.json');report=after_boss.compare(folder/'recording',candidate.__name__)
    def shops(r):
        return {x['index']:x for x in r['rows'] if x['page']=='SHOP_SCREEN'}
    base,new=map(shops,(prior,report))
    def poor(x):return {k:v for k,v in x['action_review'].items() if k in ('missing','unbound','unmatched_model_actions') and v}
    rows=[dict(index=i,command=x['command'],offered=x['offered'],before=poor(base[i]),after=poor(x)) for i,x in new.items()]
    out=dict(seed=report['seed'],edition=candidate.__name__,paired=report['checked_original_inputs'],natural=report['naturally_replayed'],
             original=report['original_inputs'],original_sha=report['journal_sha256'],compared_fields=report['field_group_checks'],shops=rows,
             nonshop_findings=dict(Counter(x['kind'] for x in report['unbound_or_different'] if x['index'] not in new)))
    write(survey.HERE/'RANDOM03.json',out);print(out['paired'],[(r['index'],list(r['before']),list(r['after'])) for r in rows])
if __name__=='__main__':main()
