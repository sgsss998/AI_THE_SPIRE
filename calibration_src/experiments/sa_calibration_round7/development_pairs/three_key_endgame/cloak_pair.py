"""Replay the 15-health second-boss path at original game controls until death or the first material difference."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .source import HERE,campaign
from . import dream_edition,twins_position,original
from ..event_deck_selection import live
from ...shop_range.audit import REL
from pathlib import Path
from types import SimpleNamespace
import gzip,json,re
def build(route='cloak-twins.json',label='CLOAK_TWINS'):
    sources={'twin-first.json':route,'full-catalyst.json':'cloak-full.json'}
    def read(path):return campaign.read(HERE/sources[path.name])
    def write(path,content):
        prefix=read(Path('full-catalyst.json'));run=read(Path('twin-first.json'))
        e,s,f=twins_position.sim.at(dream_edition,run['seed'],prefix['actions'])
        for row in content['rows']:
            if f.page=='R7_COMBAT_SINGLE_HAND':
                menu=e._remaining_menu
                hand=twins_position.cards(e)[0]
                row['visible']=[hand[j][1] for j in menu.layout.remaining]
                row['selected']=[hand[j][1] for j in menu.layout.selected]
            if row['action'] is not None:f=twins_position.sim.step(s,f,row['action'])
        return campaign.write(HERE/(label+'_POSITION.json'),content)
    _local_dependencies(twins_position.position,edition=dream_edition,campaign=SimpleNamespace(read=read,write=write))()
def retail(label='CLOAK_TWINS'):
    path=HERE/(label+'_POSITION.json');src=campaign.read(path);cfg=src['position'];seed=cfg['seed'];text=(HERE.parents[3]/'vendor/sts_lightspeed/include/constants/Relics.h').read_text()
    ids=re.findall(r'"([^"]+)"',text.split('relicIds[] {',1)[1].split('};',1)[0])
    cfg['relics']=[[ids[next(i for i,n in REL.items() if n==name)-1],counter] for name,counter in cfg['held']]
    for row in src['rows']:
        hand=row.get('hand',[])
        faces={c[1]:(c[0],c[2]) for c in hand}
        row['visible_faces']=[faces[i] for i in row.get('visible',[])]
        row['selected_faces']=[faces[i] for i in row.get('selected',[])]
    def setup(root,display):
        (root/'position').write_text(json.dumps(cfg))
        (root/'native-plan').write_text(json.dumps(dict(display=display,rows=src['rows'])))
        return ['-Dspire.r7.endgame='+str(root)]
    result=live.run(seed-(1<<64),'three-keys-cloak-twins',[HERE/'NativeTwins.java'],HERE/'cloak_peer.py',setup)
    result.update(position=campaign.sha(path),scope='Natural simulated 1278-input prefix; controlled original second-boss sequence; created cards compared by identity, upgrades and ordered hand position.')
    with gzip.open(HERE/(label+'_RETAIL.json.gz'),'wt') as output:json.dump(result,output)
    print(result['reason'],len(result['rows']),result['rows'][-1].get('diff'),flush=True)
if __name__=='__main__':
    import sys
    for task in sys.argv[1:] or ['build','retail']:{'build':build,'retail':retail}[task]()
