"""Replay the opening card, alternate selections, undo and confirmation in the original game."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from silent_env.observation import schema
from ..registered_death_queue_families import original as block,survey
from ..registered_death_lifecycle import original as old
from . import capture
HI=capture.HERE
MOVES=dict(block.MOVES,POINTY_ATTACK='POINTY_SPECIAL',ROMEO_AGONIZING_SLASH='AGONIZING_SLASH',BEAR_LUNGE='LUNGE',
           CENTURION_FURY='FURY',MYSTIC_BUFF='BUFF',ACID_SLIME_M_CORROSIVE_SPIT='WOUND_TACKLE',SPIKE_SLIME_L_LICK='FRAIL_LICK',
           ACID_SLIME_M_LICK='WEAK_LICK',ACID_SLIME_L_TACKLE='NORMAL_TACKLE',SPIKE_SLIME_M_LICK='FRAIL_LICK')
CLASSES={'POINTY':'BanditPointy','ROMEO':'BanditLeader','BEAR':'BanditBear','CENTURION':'Centurion','MYSTIC':'Healer'}
def room():
    s=block.room();insert=''.join('case "'+name+'":return new com.megacrit.cardcrawl.monsters.city.'+klass+'(offset,0);' for name,klass in CLASSES.items())
    s=s.replace('case "BLUE_SLAVER":',insert+'case "BLUE_SLAVER":')
    s=s.replace('case "THIEVERY":','case "AFTER_IMAGE":return new AfterImagePower(owner,amount);case "THIEVERY":')
    return s
def run(index):
    i=int(index);c=survey.d.read(HI/f'CASE_{i}.json');b=c['before'];act=c['action']
    if b['rows']['physical_order']!=list(range(len(b['rows']['rows']))):raise ValueError('This registration needs original-position reconstruction')
    names=lambda pile:[[b['names'][v[0]-1],*v[1:]] for v in pile]
    pp=b['player'];rel={v:k for k,v in old.cards.REL.items()};intents={v+1:k for k,v in schema()['enums']['Intent'].items()}
    actors=[]
    for m,z,x in zip(b['rows']['rows'],b['hidden']['rows'],b['raw_rows']):
        powers=m['powers'] if m['targetable'] else {}
        actors.append(dict(m,powers=powers,move=z['move_name'],move_field=MOVES.get(z['move_name'],'BITE'),misc=z['misc'],intent=intents.get(x[7],'NONE'),displayed_damage=int(x[8]),hits=int(x[9])))
    ops=[old.cards.command(act),'choose 0','replace 0','undo 0','choose 0','confirm','stop']
    cfg=dict(index=i,seed=c['job']['seed'],floor=int(b['stats'][3]),act=int(b['stats'][4]),actors=actors,
             stats=b['cash_hp'],piles=[names(v) for v in b['piles'][:3]],exhaust=names(b['exhaust']),held=[[old.cards.paired.native_relic(rel[k]),int(n)-1] for k,n in b['relics']],
             belt=[old.cards.paired.source.POTIONS.get(x) for x in b['belt'][:2]],energy=int(pp.get('energy',0)),block=int(pp.get('block',0)),
             turn=int(pp.get('turn',0))+1,powers={k[7:].upper():int(n) for k,n in pp.items() if k.startswith('status_')},
             commands=ops,screens=['NONE',*['HAND_SELECT']*5,'NONE'],**{k:b['hidden'][k] for k in ('ai','shuffle','card')})
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);r=root/'CurlRoom.java';w=root/'FixtureHand.java';r.write_text(room());w.write_text(old.previous.witness())
        out=old.previous.live.run(cfg['seed'],'retained-hand-'+str(i),[r,w,old.previous.previous.exits.source.HERE/'PriorCasualty.java',old.HERE/'Moves.java',HI.parent/'act_four_edits/rebirth/PickerClick.java'],
                                  old.previous.source.HERE/'causal_peer.py',setup)
    out.update(case=survey.d.sha(HI/f'CASE_{i}.json'),setup=cfg)
    survey.d.write(HI/f'ORIGINAL_{i}.json',out);print(i,out['status'],[(r['screen'],r['command']) for r in out['rows']],flush=True)
if __name__=='__main__':
    for i in sys.argv[1:]:run(i)
