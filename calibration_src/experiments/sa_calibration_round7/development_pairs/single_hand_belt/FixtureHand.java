package r7.handpotions;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.actions.AbstractGameAction;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;

/** Restore archived entities before playing an ordinary real card. The witness only reads object IDs and queue order. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class FixtureHand {
    static Path root;static JsonObject plan;static int stage;static String old="";
    static void restore(CardGroup pile,JsonArray seq){pile.clear();for(JsonElement el:seq){JsonArray c=el.getAsJsonArray();AbstractCard card=CardLibrary.getCopy(c.get(0).getAsString(),c.get(3).getAsInt(),0);card.costForTurn=c.get(5).getAsInt();card.freeToPlayOnce=c.get(6).getAsInt()!=0;pile.group.add(card);}}
    static JsonArray cards(CardGroup pile){JsonArray seq=new JsonArray();for(AbstractCard c:pile.group){
        JsonArray row=new JsonArray();row.add(c.uuid.toString());row.add(c.cardID);row.add(c.timesUpgraded);row.add(c.costForTurn);row.add(c.freeToPlayOnce);seq.add(row);}return seq;}
    static JsonObject powers(AbstractCreature entity){JsonObject out=new JsonObject();for(AbstractPower p:entity.powers)out.addProperty(p.ID,p.amount);return out;}
    static void observe(AbstractPlayer p,AbstractRoom r)throws Exception{
        JsonObject out=new JsonObject();out.add("hand",cards(p.hand));out.add("draw",cards(p.drawPile));out.add("discard",cards(p.discardPile));out.add("exhaust",cards(p.exhaustPile));
        out.add("selected",cards(AbstractDungeon.handCardSelectScreen.selectedCards));out.add("powers",powers(p));out.addProperty("ui",AbstractDungeon.screen.name());out.addProperty("turn",AbstractDungeon.actionManager.turn);
        JsonArray enemies=new JsonArray();for(AbstractMonster m:r.monsters.monsters){JsonObject e=new JsonObject();e.addProperty("id",m.id);e.addProperty("hp",m.currentHealth);e.addProperty("gone",m.isDeadOrEscaped());e.add("powers",powers(m));enemies.add(e);}out.add("enemies",enemies);
        JsonArray belt=new JsonArray();for(AbstractPotion b:p.potions)belt.add(b.ID);out.add("belt",belt);
        JsonArray queue=new JsonArray();for(AbstractGameAction a:AbstractDungeon.actionManager.actions){JsonArray e=new JsonArray();e.add(a.getClass().getSimpleName());e.add(a.amount);e.add(r.monsters.monsters.indexOf(a.target));queue.add(e);}out.add("queue",queue);
        String text=out.toString();if(text.equals(old))return;old=text;
        Path tmp=root.resolve("witness.tmp");Files.write(tmp,text.getBytes("UTF-8"));Files.move(tmp,root.resolve("witness"),StandardCopyOption.REPLACE_EXISTING);
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        if(Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null){root=Paths.get(System.getProperty("spire.r7.handpotions"));plan=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;
        if(Settings.seed.longValue()!=plan.get("seed").getAsLong()||p==null||AbstractDungeon.ascensionLevel!=20||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT)return;
        boolean poison=Settings.seed.longValue()==6000029;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=2;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add(poison?"2 Louse":"Small Slimes");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage==1&&room.phase==AbstractRoom.RoomPhase.COMBAT&&room.monsters!=null&&p.hand.size()>=7){
            stage=2;p.currentHealth=poison?51:31;p.maxHealth=66;p.gold=99;p.powers.clear();p.relics.clear();
            if(poison)new SnakeRing().instantObtain(p,0,false);else new Astrolabe().instantObtain(p,0,false);
            p.potions.clear();p.potionSlots=2;p.potions.add(new PotionSlot(0));p.potions.add(new PotionSlot(1));p.obtainPotion(0,poison?new PoisonPotion():new SteroidPotion());
            room.monsters.monsters.clear();AbstractMonster a=poison?new LouseNormal(-250,0):new SpikeSlime_S(-250,0,0),b=poison?new LouseDefensive(40,0):new AcidSlime_M(40,0);
            room.monsters.monsters.add(a);room.monsters.monsters.add(b);room.monsters.init();
            a.maxHealth=poison?12:11;b.maxHealth=poison?16:32;a.currentHealth=a.maxHealth;b.currentHealth=poison?4:20;
            a.powers.clear();b.powers.clear();if(poison){a.addPower(new CurlUpPower(a,10));b.addPower(new WeakPower(b,1,false));}
            a.healthBarUpdatedEvent();b.healthBarUpdatedEvent();p.healthBarUpdatedEvent();
            JsonArray piles=plan.getAsJsonArray("objects");restore(p.hand,plan.getAsJsonArray("hand_before"));
            restore(p.discardPile,piles.get(1).getAsJsonArray());restore(p.drawPile,piles.get(2).getAsJsonArray());p.exhaustPile.clear();
            p.hand.refreshHandLayout();p.hand.applyPowers();
        }
        if(stage==2&&room.monsters!=null)observe(p,room);
    }
}
