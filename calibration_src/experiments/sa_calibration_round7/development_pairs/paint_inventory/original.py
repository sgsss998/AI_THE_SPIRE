"""Play the same War Paint button in an original chest and a real spun Wheel. Compare the upgraded physical copies."""
import json
from .compare import HERE
from ... import campaign
from ..reward_cohort import original
from ..discovery_mechanics import live

def run(i):
    path,case,config=original.position(i,'RELIC')
    record=next(r for r in campaign.read(HERE/'COMPARISON.json')['cases'] if r['index']==i)
    config.update(paint_trial=True,paint_rng=record['rng_before'])
    def prepare(root,display):
        f=root/'start'
        f.write_text(json.dumps(dict(config,display=display)))
        return ['-Dspire.r7.relicOffer='+str(f),'-Dspire.r7.paint='+str(f)]
    out=live.run(case['job']['seed'],f'paint-ui-{i}',[original.HERE/'RelicOffer.java',HERE/'PaintRandom.java'],original.HERE/'peer.py',prepare)
    before,after=out['rows']
    assert len(before['deck'])==len(after['deck']) and before['deck']==config['deck']
    changes=[j for j,(a,b) in enumerate(zip(before['deck'],after['deck'])) if a!=b]
    assert all(after['deck'][j]==[before['deck'][j][0],before['deck'][j][1]+1] for j in changes)
    assert before['relics']+[['War Paint',-1]]==after['relics']
    assert all(before[k]==after[k] for k in ('belt','hp','floor','gold','keys'))
    result=after['paint_random']
    observed=[int(x) for x in result['before']],[int(x) for x in result['after']]
    out.update(index=i,source_case=campaign.sha(path),upgraded_slots=changes,observed_rng=observed,
               matched=changes==record['retail_upgrades'] and observed==(record['rng_before'],record['retail_rng_after']))
    campaign.write(HERE/f'GAME_{i}.json',out)
    assert out['matched'],(i,observed,changes,record)
    print(i,changes,after['deck'][changes[0]],after['deck'][changes[-1]],flush=True)
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:run(int(n))
