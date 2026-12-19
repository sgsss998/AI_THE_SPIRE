package r7.louse;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.LouseNormal;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.powers.CurlUpPower;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class EviscerateRoom {
    static int stage;
    static JsonObject plan;
    static void restore(CardGroup group,JsonArray source){
        group.clear();
        for(JsonElement elem:source){
            JsonArray row=elem.getAsJsonArray();
            AbstractCard c=CardLibrary.getCopy(row.get(0).getAsString(),row.get(2).getAsInt(),0);
            c.costForTurn=row.get(4).getAsInt();c.freeToPlayOnce=row.get(5).getAsInt()!=0;
            group.group.add(c);
        }
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        if(stage==2||Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null){
            Path root=Paths.get(System.getProperty("r7.louse"));
            plan=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();
        }
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||Settings.seed.longValue()!=plan.get("seed").getAsLong()||AbstractDungeon.ascensionLevel!=20||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT)return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=2;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("2 Louse");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();AbstractDungeon.closeCurrentScreen();
            AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.isScreenUp=false;AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1||room.phase!=AbstractRoom.RoomPhase.COMBAT||room.monsters==null||p.hand.size()<7)return;
        stage=2;int right=plan.get("target_hp").getAsInt();
        room.monsters.monsters.clear();room.monsters.monsters.add(new LouseNormal(-250,0));room.monsters.monsters.add(new LouseNormal(40,0));room.monsters.init();
        for(int i=0;i<2;i++){
            AbstractMonster m=room.monsters.monsters.get(i);m.maxHealth=i==0?12:right;m.currentHealth=m.maxHealth;m.currentBlock=0;m.powers.clear();
            m.addPower(new CurlUpPower(m,11));m.createIntent();m.healthBarUpdatedEvent();
        }
        p.maxHealth=72;p.currentHealth=52;p.gold=116;p.powers.clear();p.potions.clear();p.potionSlots=2;
        p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));p.obtainPotion(0,new PowerPotion());
        JsonArray piles=plan.getAsJsonArray("piles");restore(p.hand,piles.get(0).getAsJsonArray());restore(p.discardPile,piles.get(1).getAsJsonArray());
        restore(p.drawPile,piles.get(2).getAsJsonArray());restore(p.exhaustPile,piles.get(3).getAsJsonArray());
        p.hand.refreshHandLayout();p.hand.applyPowers();p.healthBarUpdatedEvent();
    }
}
