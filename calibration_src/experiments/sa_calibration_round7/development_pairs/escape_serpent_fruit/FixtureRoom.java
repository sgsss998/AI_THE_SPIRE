package r7.escapejuice;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.exordium.Sssserpent;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

/** Restore a recorded development snapshot. All subsequent potion and event commands go through the original UI. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class FixtureRoom {
    static int stage;
    static JsonObject cfg;
    public static void Postfix(AbstractDungeon unused)throws Exception{
        if (Settings.seed==null||AbstractDungeon.currMapNode==null||stage>=2)return;
        if(cfg==null)cfg=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(System.getProperty("spire.r7.escapejuice"))),"UTF-8")).getAsJsonObject();
        if(Settings.seed.longValue()!=cfg.get("seed").getAsLong())throw new IllegalStateException("wrong seed");
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||AbstractDungeon.ascensionLevel!=20||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT)return;
        boolean smoke=cfg.get("scene").getAsString().equals("smoke");
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;
            AbstractDungeon.floorNum=smoke?2:4;
            p.currentHealth=35;p.maxHealth=66;p.gold=47;
            p.relics.clear();
            new SnakeRing().instantObtain(p,0,false);
            new Cauldron().instantObtain(p,1,false);
            p.masterDeck.group.clear();
            for(JsonElement card:cfg.getAsJsonArray("deck")){
                JsonArray c=card.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
            p.potionSlots=2;p.potions.clear();p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));
            if(smoke)p.obtainPotion(0,PotionHelper.getPotion("SmokeBomb"));
            p.obtainPotion(1,PotionHelper.getPotion("Fruit Juice"));
            AbstractDungeon.overlayMenu.proceedButton.hide();
            if(smoke){
                AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add(cfg.get("encounter").getAsString());
                MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();
                AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
                AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
                AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();
            }else{
                EventRoom room=new EventRoom();AbstractDungeon.getCurrMapNode().room=room;
                room.event=new Sssserpent();room.event.onEnterRoom();stage=2;
            }
        }else if(stage==1&&smoke&&AbstractDungeon.getCurrRoom().phase==AbstractRoom.RoomPhase.COMBAT&&p.hand.size()>0){
            p.currentHealth=35;p.maxHealth=66;p.gold=47;p.healthBarUpdatedEvent();stage=2;
        }
    }
}
