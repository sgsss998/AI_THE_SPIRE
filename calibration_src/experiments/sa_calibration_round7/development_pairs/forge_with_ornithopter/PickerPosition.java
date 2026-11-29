package r7.fixedhand;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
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
import com.megacrit.cardcrawl.random.Random;
import java.util.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class PickerPosition {
    static Path root; static JsonObject plan; static int stage; static String old="";
    static Map<UUID,Integer> physical=new HashMap<>();
    static void restore(CardGroup pile,JsonArray rows){
        pile.clear();
        for(JsonElement el:rows){
            JsonArray row=el.getAsJsonArray();
            AbstractCard c=CardLibrary.getCopy(row.get(0).getAsString(),row.get(2).getAsInt(),0);
            c.costForTurn=row.get(4).getAsInt(); c.freeToPlayOnce=row.get(5).getAsInt()!=0;
            physical.put(c.uuid,row.get(1).getAsInt());pile.group.add(c);
        }
    }
    static JsonArray cards(CardGroup group){
        JsonArray rows=new JsonArray();
        for(AbstractCard c:group.group){
            JsonArray row=new JsonArray();row.add(c.uuid.toString());row.add(c.cardID);
            row.add(c.timesUpgraded);row.add(physical.containsKey(c.uuid)?physical.get(c.uuid):-1);rows.add(row);
        }
        return rows;
    }
    static JsonObject powers(AbstractCreature body){
        JsonObject out=new JsonObject();for(AbstractPower p:body.powers)out.addProperty(p.ID,p.amount);return out;
    }
    static void observe(AbstractPlayer p,AbstractRoom room)throws Exception{
        JsonObject out=new JsonObject();
        out.add("hand",cards(p.hand));out.add("draw",cards(p.drawPile));out.add("discard",cards(p.discardPile));
        out.add("exhaust",cards(p.exhaustPile));out.add("selected",cards(AbstractDungeon.handCardSelectScreen.selectedCards));
        out.add("powers",powers(p));out.addProperty("ui",AbstractDungeon.screen.name());
        out.addProperty("turn",AbstractDungeon.actionManager.turn);out.addProperty("hp",p.currentHealth);
        out.addProperty("block",p.currentBlock);out.addProperty("gold",p.gold);
        JsonArray mobs=new JsonArray();for(AbstractMonster m:room.monsters.monsters){JsonObject item=new JsonObject();
            item.addProperty("id",m.id);item.addProperty("hp",m.currentHealth);item.addProperty("targetable",!m.isDeadOrEscaped());
            item.add("powers",powers(m));mobs.add(item);}out.add("enemies",mobs);
        JsonArray queue=new JsonArray();for(AbstractGameAction a:AbstractDungeon.actionManager.actions){
            JsonArray row=new JsonArray();row.add(a.getClass().getSimpleName());row.add(a.amount);row.add(room.monsters.monsters.indexOf(a.target));queue.add(row);
        }out.add("queue",queue);
        JsonArray belt=new JsonArray();for(AbstractPotion bottle:p.potions)belt.add(bottle.ID);out.add("belt",belt);
        Random r=AbstractDungeon.potionRng;JsonArray rng=new JsonArray();rng.add(Long.toUnsignedString(r.random.getState(0)));
        rng.add(Long.toUnsignedString(r.random.getState(1)));rng.add(Integer.toString(r.counter));out.add("rng",rng);
        String text=out.toString();if(text.equals(old))return;old=text;
        Path tmp=root.resolve("witness.tmp");Files.write(tmp,text.getBytes("UTF-8"));Files.move(tmp,root.resolve("witness"),StandardCopyOption.REPLACE_EXISTING);
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        if(Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null){root=Paths.get(System.getProperty("spire.r7.fixedhand"));plan=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;long seed=plan.get("seed").getAsLong();
        if(Settings.seed.longValue()!=seed||p==null||AbstractDungeon.ascensionLevel!=20||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT)return;
        String task=plan.get("task").getAsString();JsonObject pos=plan.getAsJsonObject("position");
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=plan.get("floor").getAsInt()-1;
            AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add(task.equals("RETAIN")?"Looter":task.equals("DISCARD")?"Red Slaver":"Small Slimes");
            MapRoomNode node=new MapRoomNode(2,0);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage==1&&room.phase==AbstractRoom.RoomPhase.COMBAT&&room.monsters!=null&&p.hand.size()>=7){
            stage=2;
            JsonArray stats=pos.getAsJsonArray("hp"),vitals=pos.getAsJsonArray("vitals");
            p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
            p.currentBlock=vitals.get(0).getAsInt();com.megacrit.cardcrawl.ui.panels.EnergyPanel.setEnergy(vitals.get(1).getAsInt());
            AbstractDungeon.actionManager.turn=vitals.get(2).getAsInt()+1;
            p.powers.clear();p.relics.clear();if(task.equals("RETAIN")){new TinyHouse().instantObtain(p,0,false);p.addPower(new RetainCardPower(p,1));}else {new SnakeRing().instantObtain(p,0,false);new ToyOrnithopter().instantObtain(p,1,false);}
            p.potions.clear();p.potionSlots=2;
            for(int i=0;i<2;i++)p.potions.add(new PotionSlot(i));
            if(task.equals("RETAIN"))p.obtainPotion(0,new RegenPotion());
            if(task.equals("EXHAUST_MANY"))p.obtainPotion(1,new GamblersBrew());
            if(task.equals("DISCARD")){p.obtainPotion(0,new BlessingOfTheForge());}
            room.monsters.monsters.clear();
            if(task.equals("RETAIN"))room.monsters.monsters.add(new Looter(0,0));
            else if(task.equals("DISCARD"))room.monsters.monsters.add(new SlaverRed(0,0));
            else{room.monsters.monsters.add(new SpikeSlime_S(-250,0,0));room.monsters.monsters.add(new AcidSlime_M(40,0));}
            room.monsters.init();
            for(int i=0;i<room.monsters.monsters.size();i++){
                AbstractMonster m=room.monsters.monsters.get(i);
                JsonObject b=pos.getAsJsonObject("corpses").getAsJsonArray("rows").get(i).getAsJsonObject();
                m.maxHealth=b.get("max").getAsInt();m.currentHealth=b.get("hp").getAsInt();m.powers.clear();
                if(task.equals("RETAIN")){m.addPower(new ThieveryPower(m,20));m.addPower(new WeakPower(m,1,false));}
                m.createIntent();m.healthBarUpdatedEvent();
            }
            JsonArray rng=pos.getAsJsonArray("rng");Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(rng.get(0).getAsString()),Long.parseUnsignedLong(rng.get(1).getAsString()));
            r.counter=rng.get(2).getAsInt();AbstractDungeon.potionRng=r;
            restore(p.hand,pos.getAsJsonArray("slots"));restore(p.discardPile,pos.getAsJsonArray("discard"));restore(p.drawPile,pos.getAsJsonArray("draw"));
            p.exhaustPile.clear();p.hand.refreshHandLayout();p.hand.applyPowers();p.healthBarUpdatedEvent();
        }
        if(stage==2&&room.monsters!=null)observe(p,room);
    }
}
