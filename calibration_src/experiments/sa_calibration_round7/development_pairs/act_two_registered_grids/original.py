"""Run controlled copies of both photographed positions through the original engine and event UI."""
import json,sys
from .source import HERE,campaign
from ..library_egg_belt import source as old
from ..event_deck_selection import live

SCRIPTS={
 'lib_same': ['read','use0','reject-cancel','pick9','leave'],
 'lib_drop':['read','drop0','pick0','leave'],
 'lib_last':['read','pick19','leave'],
 'lib_rest':['rest','leave'],
 'aug_duplicates':['open','slot1','slot1','slot2','slot1','leave'],
 'aug_special':['open','slot28','slot13','leave'],
 'aug_reversed':['open','slot13','slot28','leave'],
 'aug_special_pair':['open','slot29','slot30','leave'],
}
def run(name):
    i=2353 if name.startswith('lib_') else 1052
    case=campaign.read(HERE/f'SOURCE_{i}.json');cfg={k:case[k] for k in ('stats','keys','deck','belt','held')}
    cfg.update(seed=str(case['job']['seed']),rng=list(map(str,case['rng'])),script=SCRIPTS[name])
    src,peer,prop=((old.HERE/'LibraryPosition.java',old.HERE/'peer.py','library') if i==2353 else
                    (HERE/'AugmentPosition.java',HERE/'aug_peer.py','aug'))
    path=HERE/f'ORIGINAL_{name}.json'
    if path.exists():
        out=campaign.read(path);assert out['fixture_sources'][src.name]==campaign.sha(src) and out['peer']==campaign.sha(peer);return
    def prepare(folder,display):
        (folder/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dspire.r7.'+prop+'='+str(folder/'plan')]
    out=live.run(case['job']['seed'],'registered-grid-'+name,[src],peer,prepare)
    out.update(peer=campaign.sha(peer),case=campaign.sha(HERE/f'SOURCE_{i}.json'),script=SCRIPTS[name])
    campaign.write(path,out);print(name,len(out['rows']),out.get('rejected'),flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or SCRIPTS:run(name)
