package r7.mushroommemory;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.FungiBeast;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.nio.file.*;

/** Place only the pre-lethal position. The retail engine executes the kill, Spore Cloud, draw, potion and grid. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class MushroomMemory {
    static int stage;static JsonObject plan;
    public static void Postfix(AbstractDungeon ignored) throws Exception {
        if(stage==2||Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null)plan=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(System.getProperty("r7.mushrooms"),"plan")),"UTF-8")).getAsJsonObject();
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20||Settings.seed.longValue()!=plan.get("seed").getAsLong())return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=6;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Small Slimes");
            MapRoomNode node=new MapRoomNode(3,6);node.room=new MonsterRoom();AbstractDungeon.closeCurrentScreen();
            AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.isScreenUp=false;AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1||room.phase!=AbstractRoom.RoomPhase.COMBAT||room.monsters==null||p.hand.size()<7)return;
        stage=2;room.monsters.monsters.clear();
        for(int j=0;j<3;j++)room.monsters.monsters.add(new FungiBeast(-410+205*j,0));
        room.monsters.init();
        for(int j=0;j<3;j++){
            AbstractMonster m=room.monsters.monsters.get(j);m.maxHealth=j==0?25:24;m.currentHealth=j==2?6:m.maxHealth;m.currentBlock=0;
            m.powers.clear();m.powers.add(new SporeCloudPower(m,2));if(j==2)m.powers.add(new WeakPower(m,1,false));
            m.setMove((byte)2,AbstractMonster.Intent.BUFF);m.applyPowers();m.createIntent();m.healthBarUpdatedEvent();
        }
        p.powers.clear();p.currentHealth=48;p.maxHealth=66;p.currentBlock=0;p.gold=197;p.healthBarUpdatedEvent();
        AbstractRelic lament=new NeowsLament();lament.instantObtain(p,p.relics.size(),false);lament.setCounter(-2);
        AbstractRelic burner=new IncenseBurner();burner.instantObtain(p,p.relics.size(),false);burner.counter=1;
        p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));p.obtainPotion(0,new LiquidMemories());
        CardGroup[] groups={p.hand,p.discardPile,p.drawPile};int i=0;
        for(JsonElement stack:plan.getAsJsonArray("piles")){
            CardGroup group=groups[i++];group.clear();
            for(JsonElement value:stack.getAsJsonArray()){
                JsonObject row=value.getAsJsonObject();AbstractCard card=CardLibrary.getCopy(row.get("name").getAsString());
                if(row.get("upgraded").getAsInt()>0)card.upgrade();group.group.add(card);
            }
        }
        EnergyPanel.setEnergy(1);p.hand.refreshHandLayout();p.hand.applyPowers();
    }
}
