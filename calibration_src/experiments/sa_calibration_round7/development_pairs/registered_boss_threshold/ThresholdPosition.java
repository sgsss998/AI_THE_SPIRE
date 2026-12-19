package r7.threshold;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.exordium.SlimeBoss;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ThresholdPosition {
    static int stage; static JsonObject cfg; static Path root;
    public static void Postfix(AbstractDungeon ignored)throws Exception {
        if(stage==2 || Settings.seed==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null)return;
        if(cfg==null){root=Paths.get(System.getProperty("r7.split.threshold"));cfg=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20 || Settings.seed.longValue()!=cfg.get("seed").getAsLong())return;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=15;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Slime Boss");
            MapRoomNode node=new MapRoomNode(3,14);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1 || room.phase!=AbstractRoom.RoomPhase.COMBAT || room.monsters==null || p.hand.size()<7)return;
        SlimeBoss boss=(SlimeBoss)room.monsters.monsters.get(0);
        if(boss.currentHealth!=150 || boss.maxHealth!=150)throw new IllegalStateException("Unexpected original Slime Boss");
        stage=2;
        int index=cfg.get("index").getAsInt(),hp=cfg.get("hp").getAsInt(),poison=cfg.get("poison").getAsInt();
        p.currentHealth=35;p.maxHealth=index==759?66:60;p.currentBlock=index==759?13:0;p.healthBarUpdatedEvent();
        p.powers.clear();p.relics.clear();
        if(index==759)p.powers.add(new StrengthPower(p,1));
        for(JsonElement obj:cfg.getAsJsonArray("held")){
            AbstractRelic r=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+obj.getAsString()).newInstance();
            r.instantObtain(p,p.relics.size(),false);
        }
        p.energy.energyMaster=index==759?4:3;p.energy.energy=p.energy.energyMaster;
        com.megacrit.cardcrawl.ui.panels.EnergyPanel.setEnergy(0);
        if(!boss.hasPower("Split") || boss.hasPower("Poison"))throw new IllegalStateException("Unexpected original boss powers");
        boss.currentBlock=0;
        boss.damage(new DamageInfo(p,150-hp,DamageInfo.DamageType.HP_LOSS));
        if(poison>0)boss.powers.add(new PoisonPower(boss,p,poison));
        boss.applyPowers();boss.createIntent();boss.healthBarUpdatedEvent();
        p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Slimed"));p.hand.refreshHandLayout();p.hand.applyPowers();
        p.drawPile.clear();for(int i=0;i<12;i++)p.drawPile.addToTop(CardLibrary.getCopy("Strike_G"));
    }
    @SpirePatch(clz=SlimeBoss.class,method="takeTurn")
    public static class CaptureTurn {
        public static void Prefix(SlimeBoss boss)throws Exception {
            if(stage!=2)return;
            JsonObject row=new JsonObject();row.addProperty("hp",boss.currentHealth);
            row.addProperty("next_move",boss.nextMove);row.addProperty("intent",boss.intent.name());
            row.addProperty("poison",boss.hasPower("Poison")?boss.getPower("Poison").amount:0);
            Files.write(root.resolve("boss_turn"),row.toString().getBytes("UTF-8"));
        }
    }
}
