"""Run original Setup and Liquid Memories from each exact pre-card inventory and enemy party."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import source
from ..event_deck_selection import live
from ..registered_enemy_exits import original as exits
from ..single_hand_belt import source as hand
from ..fixed_hand_bottles.session import reader

P=source.HERE
def room():
    t=(exits.source.HERE/'CurlRoom.java').read_text()
    t=t.replace('case "THIEVERY":','case "ARTIFACT":return new ArtifactPower(owner,amount);\n        case "REGEN":return new RegenerateMonsterPower((AbstractMonster)owner,amount);\n        case "THIEVERY":')
    t=t.replace('case "BLUE_SLAVER":','case "ACID_SLIME_M":return new AcidSlime_M(offset,0);\n        case "SPIKE_SLIME_M":return new SpikeSlime_M(offset,0);\n        case "SENTRY":return new Sentry(offset,0);\n        case "BLUE_SLAVER":')
    t=t.replace('c.cost=r.get(3).getAsInt();c.costForTurn=r.get(4).getAsInt();','if(!c.cardID.equals("AscendersBane")){c.cost=r.get(3).getAsInt();c.costForTurn=r.get(4).getAsInt();}')
    return t

def witness():
    t=(hand.HERE/'FixtureHand.java').read_text()
    start=t.index('    public static void Postfix')
    return t[:start]+'''    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        String path=System.getProperty("r7.curl");if(path==null)return;
        root=Paths.get(path);if(!Files.exists(root.resolve("prior_stable")))return;
        observe(AbstractDungeon.player,AbstractDungeon.getCurrRoom());
    }
}
'''

def run(i,branch):
    c=source.campaign.read(P/f'CASE_{i}.json');b=c['before'];job,row,actions=source.case(i)
    e,s,f=source.replay(source.parent,job,actions[:-1])
    pp=b['player'];cards=b['cards'];inv={n:k for k,n in exits.REL.items()}
    names=lambda pile:[[cards[r[0]-1],*r[1:]] for r in pile]
    arrays=[names(p) for p in b['piles'][:3]]
    n=len(c['after']['piles'][0])
    if i==1504:
        cmds=['potion use 0','choose '+str(branch),'stop']
    else:
        cmds=['play '+str(actions[-1]+1)]
        if branch<0:
            # Undo each physical occurrence once. It returns at the right of the hand.
            cmds+=['choose 0','undo']*n+['choose 0','replace 0','confirm','stop']
        else:
            cmds+=['choose '+str(branch),'confirm','stop']
    cfg=dict(index=i,seed=job['seed'],floor=row['floor'],actors=b['rows']['rows'],stats=b['cash_hp'],
       held=[[exits.paired.native_relic(inv[k]),n-1] for k,n in b['relics']],
       belt=['LiquidMemories' if k else None for k in b['belt'][:2]],piles=arrays,
       exhaust=names(reader().exhaust(e._source._env)),energy=int(pp.get('energy',0)),block=int(pp.get('block',0)),
       turn=int(pp.get('turn',0))+1,powers={k[7:].upper():int(v) for k,v in pp.items() if k.startswith('status_')},commands=cmds)
    cfg['held']=[[{'Duvu Doll':'Du-Vu Doll'}.get(k,k),n] for k,n in cfg['held']]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.curl='+str(root),'-Dspire.r7.picker='+str(root)]
    peer=P/'peer.py'
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);room_file=folder/'CurlRoom.java';observer=folder/'FixtureHand.java'
        room_file.write_text(room());observer.write_text(witness())
        classes=[room_file,observer,exits.source.HERE/'PriorCasualty.java',hand.HERE.parent/'act_four_edits/rebirth/PickerClick.java']
        result=live.run(job['seed'],f'bound-setup-{i}-{branch}',classes,peer,prepare)
    result.pop('last',None);result.update(cfg=cfg,peer=source.campaign.sha(peer),case=source.campaign.sha(P/f'CASE_{i}.json'))
    source.campaign.write(P/f'RETAIL_{i}_{branch}.json',result)
    print(i,branch,len(result['rows']),flush=True)
if __name__=='__main__':
    for pair in sys.argv[1:]:
        i,j=map(int,pair.split(':'));run(i,j)
