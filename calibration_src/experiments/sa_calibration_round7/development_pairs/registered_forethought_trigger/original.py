"""Play unupgraded Forethought against the captured Gremlin Nob in the retail game."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import capture
from ..single_hand_belt import source
from ..event_deck_selection import live

def java():
    t=(source.HERE/'FixtureHand.java').read_text()
    t=t.replace('card.costForTurn=c.get(5).getAsInt();','card.costForTurn=c.get(5).getAsInt()==-3 && card.cardID.equals("AscendersBane") ? card.cost : c.get(5).getAsInt();')
    t=t.replace('AbstractDungeon.floorNum=2','AbstractDungeon.floorNum=5').replace('node.room=new MonsterRoom();','node.room=new MonsterRoomElite();')
    t=t.replace('AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add(poison?"2 Louse":"Small Slimes");',
                'AbstractDungeon.eliteMonsterList.clear();AbstractDungeon.eliteMonsterList.add("Gremlin Nob");')
    start=t.index('            stage=2;p.currentHealth=')
    end=t.index('            JsonArray piles=',start)
    t=t[:start]+"""            stage=2;p.currentHealth=1;p.maxHealth=66;p.gold=81;p.powers.clear();p.relics.clear();
            new SnakeRing().instantObtain(p,0,false);
            p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));
            AbstractMonster m=room.monsters.monsters.get(0);
            if(!m.id.equals("GremlinNob"))throw new IllegalStateException(m.id);
            m.currentHealth=67;m.maxHealth=85;m.currentBlock=0;m.powers.clear();m.healthBarUpdatedEvent();
            p.addPower(new RegenPower(p,5));p.healthBarUpdatedEvent();
            com.megacrit.cardcrawl.ui.panels.EnergyPanel.setEnergy(0);
"""+t[end:]
    t=t.replace('out.addProperty("turn",AbstractDungeon.actionManager.turn);',
                'out.addProperty("turn",AbstractDungeon.actionManager.turn);out.addProperty("hp",p.currentHealth);out.addProperty("energy",com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount);')
    return t

def peer():
    t=(source.HERE/'peer.py').read_text().replace("g['floor']!=3","g['floor']!=6")
    t=t.replace("or w['turn']!=2", "or w['turn']!=1")
    t=t.replace("last=dict(screen=ui,commands=cmds,belt=pots,object_state=w)",
                "last=dict(screen=ui,commands=cmds,belt=pots,object_state=w,options=g.get('choice_list',[]),limits={k:view.get(k) for k in ('max_cards','can_pick_zero')} if ui=='HAND_SELECT' else None)")
    return t

PLANS={'curse':['choose 0'],'defend':['choose 1'],'neutralize':['choose 2'],
       'undo':['choose 0','undo','choose 0'],'replace':['choose 0','replace 0']}

def control(branch):
    t=peer()
    if branch not in ('undo','replace'):return t
    t=t.replace("('potion','choose','confirm','undo')","('potion','choose','confirm','undo','replace')")
    t=t.replace("op!='undo' and op not in cmds","op not in ('undo','replace') and op not in cmds")
    t=t.replace("cmd='key CANCEL' if op=='undo' else target","cmd=target")
    t=t.replace("old=w;save('running');print(cmd,flush=True)",
                "old=w;save('running')\n            if op in ('undo','replace'):\n                tmp=root/'click.tmp';tmp.write_text(cmd);tmp.replace(root/'pick')\n            else:print(cmd,flush=True)")
    return t
def run(branch):
    folder=capture.HERE
    inp=capture.campaign.read(folder/'INPUT.json')
    before=inp['before']
    objects=[[[before['cards'][c[0]-1],*c] for c in pile] for pile in before['piles'][:3]]
    cfg=dict(seed=inp['job']['seed'],hand_before=objects[0],objects=objects,script=['play 3',*PLANS[branch],'confirm','stop'])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.handpotions='+str(root),'-Dspire.r7.picker='+str(root)]
    with TemporaryDirectory() as temp:
        path=Path(temp);src=path/'FixtureHand.java';peer_path=path/'peer.py'
        src.write_text(java());peer_path.write_text(control(branch))
        sources=[src]
        if branch in ('undo','replace'):sources.append(source.HERE.parent/'act_four_edits/rebirth/PickerClick.java')
        r=live.run(cfg['seed'],'registered-forethought-'+branch,sources,peer_path,prepare)
        r.update(peer=capture.campaign.sha(peer_path),input=capture.campaign.sha(folder/'INPUT.json'))
    capture.campaign.write(folder/f'ORIGINAL_{branch}.json',r)
    print(branch,[(row['screen'],row.get('command'),row['limits']) for row in r['rows']],flush=True)
if __name__=='__main__':
    import sys
    for branch in sys.argv[1:]:run(branch)
