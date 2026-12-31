"""Independently play the lethal card, then one of the nine physical inputs, in original retail executables."""
import gzip
import json
import re
import sys
from .source import HERE,campaign
from ..event_deck_selection import live
from ...shop_range.audit import REL

TRIALS={
 'dex':['potion use 1'],'fairy-drop':['potion discard 0'],'dex-drop':['potion discard 1'],
 'left':['play 5 0'],'boss':['play 5 2'],'escape':['play 2'],'expertise':['play 4'],
 'survivor':['play 6','choose 0','confirm'],'end':['end'],'fairy-passive':['potion use 0'],
 'picker-dex':['play 6','potion use 1','choose 0','confirm'],
 'picker-selected':['play 6','choose 0','potion use 1','confirm'],
 'picker-fairy-drop':['play 6','potion discard 0','choose 0','confirm'],
 'picker-dex-drop':['play 6','potion discard 1','choose 0','confirm'],
 'corpse-clock':['@wait corpse'],
 'end-confirm':['end','confirm'],'retain-dex':['end','potion use 1','confirm'],
 'two-discards':['play 5 2','play 4','play 2','play 6 0','play 3','choose 2','confirm',
                 'play 3','choose 0','choose 2','confirm','play 2','end','choose 1','confirm']}
def run(branch):
    pos=campaign.read(HERE/'CULTIST_EDGE.json');seed=pos['seed'];cfg=pos['before']
    header=HERE.parents[3]/'vendor/sts_lightspeed/include/constants/Relics.h'
    ids=re.findall(r'"([^"]+)"',header.read_text().split('relicIds[] {',1)[1].split('};',1)[0])
    cfg['seed']=str(seed)
    cfg['powers']['retain_cards']=int(campaign.read(HERE/'CULTIST_POSITION.json')['raw'][1740])
    assert cfg['powers']['retain_cards']>0
    cfg['relics']=[[ids[next(k for k,v in REL.items() if v==name)-1],cnt] for name,cnt in cfg['relics']]
    cmds=[pos['command'],*TRIALS[branch]]
    def prepare(root,display):
        (root/'position').write_text(json.dumps(cfg))
        (root/'native-plan').write_text(json.dumps(dict(display=display,commands=cmds)))
        return ['-Dspire.r7.cultist='+str(root)]
    signed=seed if seed<1<<63 else seed-(1<<64)
    sources=[HERE/'NativeCultists.java']
    if branch in ('two-discards','end-confirm','retain-dex'):sources.append(HERE/'NativeCultistBaseCosts.java')
    result=live.run(signed,'f50-cultist-'+branch,sources,HERE/'cultist_peer.py',prepare)
    result.update(seed_u64=seed,scenario=branch,commands=cmds,initial_source=campaign.sha(HERE/'CULTIST_EDGE.json'))
    print(branch,result['reason'],len(result['rows']),flush=True)
    if not result['rows']:raise RuntimeError('Original did not reach restored position')
    (HERE/'cultist_retail').mkdir(exist_ok=True)
    with gzip.open(HERE/'cultist_retail'/f'{branch}.json.gz','wt') as output:json.dump(result,output)
if __name__=='__main__':
    for which in sys.argv[1:] or TRIALS:run(which)
