"""Run actual installed-game branches with exact inventory, deck, and pre-decision RNG."""
import json
from . import source
from ..library_egg_belt import source as baseline
from ..event_deck_selection import live
PLANS={3080:{'last':['read','reject-cancel','pick19','leave']},
       3335:{'keep':['read','use0','reject-cancel','pick10','leave'],'discard':['read','drop0','pick0','leave']},
       3441:{'first':['read','pick0','leave']},
       3637:{'middle':['read','pick12','leave']}}
def record(i,name):
    path=source.HERE/f'SOURCE_{i}.json'
    case=source.campaign.read(path) if path.exists() else source.recover(i)
    cfg={k:case[k] for k in ('stats','keys','deck','belt','held')}
    cfg.update(seed=str(case['job']['seed']),rng=list(map(str,case['rng'])),script=PLANS[i][name])
    fixture=baseline.HERE/'LibraryPosition.java';peer=baseline.HERE/'peer.py'
    output=source.HERE/f'ORIGINAL_{i}_{name}.json'
    if output.exists():
        d=source.campaign.read(output)
        if d['fixture_sources'][fixture.name]!=source.campaign.sha(fixture) or d['peer']!=source.campaign.sha(peer) or d['start']!=source.campaign.sha(path):raise ValueError('Original source changed')
        return
    def prepare(folder,display):
        (folder/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.library='+str(folder/'plan')]
    d=live.run(case['job']['seed'],f'library-calibration-{i}-{name}',[fixture],peer,prepare)
    d.update(start=source.campaign.sha(path),peer=source.campaign.sha(peer),script=PLANS[i][name],case=i)
    source.campaign.write(output,d)
    print(i,name,len(d['rows']),flush=True)
if __name__=='__main__':
    for i in source.CASES:
        for name in PLANS[i]:record(i,name)
