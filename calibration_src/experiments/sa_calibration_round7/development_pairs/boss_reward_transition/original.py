from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import subprocess
from experiments.common_relic193.pools import ROOT
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from . import repro,conditions
from ... import campaign

def run():
    assert campaign.sha(JAR)==RETAIL
    classes=('dungeons.AbstractDungeon','ui.buttons.ProceedButton','rooms.TreasureRoomBoss','relics.MawBank','characters.AbstractPlayer','relics.BloodyIdol','core.AbstractCreature','relics.MagicFlower','relics.MarkOfTheBloom','relics.MealTicket')
    methods=dump(classes);required={
        (classes[0],'nextRoomTransition(Lcom/megacrit/cardcrawl/saveAndContinue/SaveFile;)V'):('floorNum','onEnterRoom','onPlayerEntry','justEnteredRoom'),
        (classes[1],'goToTreasureRoom()V'):('TreasureRoomBoss','nextRoomTransitionStart'),
        (classes[2],'onPlayerEntry()V'):('BossChest','TreasureRoomBoss.chest'),
        (classes[3],'onEnterRoom(Lcom/megacrit/cardcrawl/rooms/AbstractRoom;)V'):('usedUp','BIPUSH 12','gainGold'),
        (classes[4],'gainGold(I)V'):('Ectoplasm','RETURN','goldGained','onGainGold'),
        (classes[5],'onGainGold()V'):('ICONST_5','heal'),
        (classes[6],'heal(IZ)V'):('onPlayerHeal','maxHealth'),
        (classes[7],'onPlayerHeal(I)I'):('COMBAT','1.5'),
        (classes[8],'onPlayerHeal(I)I'):('ICONST_0',),
        (classes[9],'justEnteredRoom(Lcom/megacrit/cardcrawl/rooms/AbstractRoom;)V'):('ShopRoom','heal'),
    }
    proof={}
    for (cls,k),tags in required.items():
        text='\n'.join(methods[cls][k]);assert all(t in text for t in tags),(cls,k,tags)
        proof[cls+'#'+k]=dict(sha256=sha256(text.encode()).hexdigest(),required=tags)
    ecj,=[r for r in campaign.read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in r['path']]
    assert campaign.sha(Path(ecj['path']))==ecj['sha256']
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        d=Path(tmp);boot=d/'boot';src=d/'HeadlessBoot.java';mark='"characters.AbstractPlayer"'
        extra=('ui.panels.TopPanel','relics.MawBank','relics.BloodyIdol','relics.Ectoplasm','relics.MagicFlower','relics.MarkOfTheBloom','relics.MealTicket','relics.GoldenIdol','relics.CeramicFish','rooms.MonsterRoomBoss','rooms.TreasureRoomBoss','actions.GameActionManager','helpers.Hitbox','map.MapRoomNode','vfx.combat.HealEffect','core.CardCrawlGame','core.Settings')
        src.write_text((ROOT/'experiments/golden_loot193/HeadlessBoot.java').read_text().replace(mark,','.join('"'+v+'"' for v in extra)+','+mark))
        def do(*args):
            proc=subprocess.run([java,*args],cwd=d,capture_output=True,text=True)
            if proc.returncode:raise RuntimeError(proc.stdout[-500:]+proc.stderr[-1300:])
            return proc.stdout
        do('-jar',ecj['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',d,src,repro.HERE/'RetailEntry.java',repro.HERE/'EntryDisplay.java',campaign.HERE/'neow/RetailBox.java')
        for name in ('HeadlessBoot','EntryDisplay'):do('-cp',f'{d}:{cp}',name,JAR,boot)
        file=d/'inputs.tsv';file.write_text('\n'.join('\t'.join([name,str(mask),str(bank),','.join(relics),str(hp)]) for name,mask,bank,relics,hp in conditions.CASES))
        out=do('-Djava.awt.headless=true','-cp',f'{boot}:{d}:{cp}','RetailEntry',file)
    lines=[r.split('\t') for r in out.splitlines() if r.startswith('ENTRY\t')];rows=[]
    for (_,name,hp,gold,keys),c in zip(lines,conditions.CASES,strict=True):
        assert name==c[0] and int(keys)==c[1]
        rows.append(dict(case=name,keys=int(keys),active=c[2],held=c[3],before_hp=c[4],before_gold=139,after_hp=int(hp),after_gold=int(gold)))
    campaign.write(repro.HERE/'ORIGINAL.json',dict(retail_sha256=RETAIL,source='Actual player, room-entry relic callbacks, gainGold and heal methods on a completed boss room and actual boss-treasure room, plus bytecode for the original transition ordering.',methods=proof,cases=rows))
    print(len(rows))
if __name__=='__main__':run()
