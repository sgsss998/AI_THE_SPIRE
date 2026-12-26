package r7.secondleader;
import java.nio.file.*;
import java.lang.reflect.Field;
import java.util.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.actions.unique.SummonGremlinAction;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.GremlinLeader;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.random.Random;
/** Restore the previously seen formation and two source RNGs just before the original summon actions are queued. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class FixtureLeader {
    static int stage=0;
    static JsonObject cfg;
    static final ArrayList<AbstractMonster> prior=new ArrayList<>();
    static ArrayList<AbstractMonster> completed;
    static final Gson gson=new Gson();
    static Path config;
    static Random rng(JsonArray values){
        Random r=new Random(1L);r.counter=values.get(0).getAsInt();
        r.random.setState(Long.parseUnsignedLong(values.get(1).getAsString()),Long.parseUnsignedLong(values.get(2).getAsString()));
        return r;
    }
    static void body(AbstractMonster m,int max,int health){
        m.init();m.maxHealth=max;m.currentHealth=health;m.currentBlock=0;
        m.isDead=health==0;m.isDying=health==0;m.powers.clear();m.healthBarUpdatedEvent();
    }
    public static void Postfix(AbstractDungeon dungeon)throws Exception{
        if(Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        String file=System.getProperty("spire.r7.secondLeader");if(file==null)return;
        if(cfg==null){config=Paths.get(file);cfg=new JsonParser().parse(new String(Files.readAllBytes(config),"UTF-8")).getAsJsonObject();}
        if(Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString()))throw new IllegalStateException("Wrong run seed");
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.actNum=1;CardCrawlGame.dungeon=new TheCity(p,new ArrayList<String>());
            AbstractDungeon.floorNum=28;AbstractDungeon.actNum=2;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Gremlin Leader");
            MapRoomNode node=new MapRoomNode(3,9);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage==1&&room.phase==AbstractRoom.RoomPhase.COMBAT&&room.monsters!=null&&p.hand.size()>=5){
            GremlinLeader boss=(GremlinLeader)room.monsters.monsters.get(2);
            AbstractMonster survivor=new GremlinFat(-366,-4),oldSneak=new GremlinThief(-366,-4),
                oldFat=new GremlinFat(-170,6),oldAngry=new GremlinWarrior(-170,6);
            Collections.addAll(prior,survivor,oldSneak,oldFat,oldAngry,boss);
            room.monsters.monsters.clear();room.monsters.monsters.addAll(prior);
            body(survivor,17,7);body(oldSneak,15,0);body(oldFat,17,0);body(oldAngry,23,0);body(boss,149,110);
            AbstractMonster[] slots={survivor,oldFat,null};
            Field field=GremlinLeader.class.getDeclaredField("gremlins");field.setAccessible(true);field.set(boss,slots);
            AbstractDungeon.aiRng=rng(cfg.getAsJsonArray("ai_before"));AbstractDungeon.monsterHpRng=rng(cfg.getAsJsonArray("hp_before"));
            AbstractDungeon.aiRng.random(99); // Existing Fat gremlin rolled its next move before the leader's turn.
            AbstractDungeon.actionManager.addToBottom(new SummonGremlinAction(slots));
            AbstractDungeon.actionManager.addToBottom(new SummonGremlinAction(slots));
            p.hand.clear();p.hand.addToHand(new Strike_Green());p.hand.refreshHandLayout();p.hand.applyPowers();
            p.currentHealth=53;p.maxHealth=66;p.healthBarUpdatedEvent();
            stage=2;return;
        }
        if(stage>=2&&room.monsters!=null&&room.monsters.monsters.size()==7){
            if(completed==null)completed=new ArrayList<>(room.monsters.monsters);
            JsonArray records=new JsonArray();
            for(AbstractMonster actor:room.monsters.monsters){
                JsonObject r=new JsonObject();r.addProperty("id",actor.id);r.addProperty("previous_object",prior.indexOf(actor));
                r.addProperty("same_object",completed.indexOf(actor));r.addProperty("dead",actor.isDeadOrEscaped());
                r.addProperty("hp",actor.currentHealth);r.addProperty("max",actor.maxHealth);r.addProperty("block",actor.currentBlock);records.add(r);
            }
            Path dest=config.resolveSibling("objects"),tmp=config.resolveSibling("objects-tmp");
            Files.write(tmp,gson.toJson(records).getBytes("UTF-8"));Files.move(tmp,dest,StandardCopyOption.REPLACE_EXISTING);
        }
    }
}
