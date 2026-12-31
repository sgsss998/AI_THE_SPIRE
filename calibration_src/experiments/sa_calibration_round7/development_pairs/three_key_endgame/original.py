from pathlib import Path
import json,gzip
from .source import HERE,campaign
from ..event_deck_selection import live
from ...shop_range.audit import REL
def run():
    raw=campaign.read(HERE/'TWINS_POSITION.json');cfg=raw['position'];u64=cfg['seed'];signed=u64 if u64<1<<63 else u64-(1<<64)
    header=HERE.parents[3]/'vendor/sts_lightspeed/include/constants/Relics.h'
    text=header.read_text().split('relicIds[] {',1)[1].split('};',1)[0]
    import re
    ids=re.findall(r'"([^"]+)"',text)
    cfg['relics']=[[ids[next(k for k,v in REL.items() if v==name)-1],cnt] for name,cnt in cfg['held']]
    def prepare(root,display):
        (root/'position').write_text(json.dumps(cfg))
        (root/'native-plan').write_text(json.dumps(dict(display=display,rows=raw['rows'])))
        return ['-Dspire.r7.endgame='+str(root)]
    result=live.run(signed,'three-keys-second-boss',[HERE/'NativeTwins.java'],HERE/'peer.py',prepare)
    result.update(seed_u64=u64,model=raw['signature'],position=campaign.sha(HERE/'TWINS_POSITION.json'),scope='Controlled original Donu and Deca reached with matched relics and physical starting cards; original game executes subsequent commands.')
    with gzip.open(HERE/'TWINS_RETAIL.json.gz','wt') as s:json.dump(result,s,ensure_ascii=False)
    print(result['reason'],len(result['rows']),result['rows'][-1]['diff'] if result['rows'] else {},flush=True)
if __name__=='__main__':run()
