from pathlib import Path
import json,gzip,sys
from ..event_deck_selection import live
HERE=Path(__file__).resolve().parent
DECK=[('AscendersBane',0,0),('RitualDagger',0,208),('RitualDagger',0,208),('Defend_G',0,0),('Strike_G',0,0),('Survivor',0,0),('Neutralize',0,0)]
def run(name,seed=35,clock=False,fixes=None,output=None,finish_victory=False):
    heart=name.startswith('heart')
    cfg=dict(seed=seed,defining='pre-room conditions only',scenario=name,deck=DECK,heart=heart,hp=2 if name=='heart-fragile' else 66,floor=56 if heart else 55)
    if name=='heart-victory':
        cfg.update(deck=[('AscendersBane',0,0),('Deadly Poison',1,0),('Deadly Poison',1,0),('Catalyst',1,0),('Catalyst',1,0),('Catalyst',1,0),('Wraith Form v2',1,0),('Adrenaline',1,0)],pyramid=True)
    if finish_victory:cfg['finish_victory']=True
    if fixes is not None:cfg["fixes"]=fixes
    def begin(root,display):
        (root/'config').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.fourth='+str(root)]
    sources=[HERE/'NativeFourth.java']+([HERE/'ClockRead.java'] if clock else [])
    res=live.run(seed,'act4-'+name,sources,HERE/'peer.py',begin)
    res['conditions']=cfg
    with gzip.open(HERE/((output or name+('-clock' if clock else ''))+'-retail.json.gz'),'wt') as f:json.dump(res,f)
    print(name,len(res['rows']),res['reason'],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:] or ('shield-left','shield-right','shield-pass','heart-cap','heart-fragile'):run(name)
