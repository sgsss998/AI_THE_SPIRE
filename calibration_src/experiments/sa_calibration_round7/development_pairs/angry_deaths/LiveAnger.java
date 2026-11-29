package r7.anger;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.AbstractCreature;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;
import java.util.*;

/** Real damage/die and queued power application in the isolated, fully loaded retail process. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class LiveAnger {
    static boolean done;
    static class Queue extends GameActionManager {
        List<AbstractGameAction> q=new ArrayList<>();
        public void addToTop(AbstractGameAction a){q.add(0,a);}
        public void addToBottom(AbstractGameAction a){q.add(a);}
    }
    static int strength(AbstractMonster m){
        AbstractPower state=m.getPower("Strength");return state==null?0:state.amount;
    }
    static void save(Path root,JsonObject o)throws Exception{
        Path tmp=root.resolve("result.tmp");Files.write(tmp,new Gson().toJson(o).getBytes("UTF-8"));Files.move(tmp,root.resolve("result"),StandardCopyOption.REPLACE_EXISTING);
    }
    public static void Postfix(NeowRoom ignored)throws Exception{
        String path=System.getProperty("spire.r7.anger");if(done||path==null)return;done=true;
        Path root=Paths.get(path);JsonObject output=new JsonObject();JsonArray results=new JsonArray();output.add("rows",results);
        try{
            JsonArray inputs=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("trials")),"UTF-8")).getAsJsonArray();
            AbstractPlayer p=AbstractDungeon.player;p.relics.clear();p.powers.clear();
            for(JsonElement elem:inputs){
                JsonObject row=elem.getAsJsonObject();int h=row.get("hp_before").getAsInt();
                GremlinWarrior mad=new GremlinWarrior(0,0);GremlinFat other=new GremlinFat(260,0);
                MonsterRoom room=new MonsterRoom();AbstractDungeon.getCurrMapNode().setRoom(room);room.phase=AbstractRoom.RoomPhase.COMBAT;
                room.monsters=new MonsterGroup(new AbstractMonster[]{mad,other});
                Queue queue=new Queue();AbstractDungeon.actionManager=queue;
                room.monsters.init();mad.createIntent();other.createIntent();
                mad.maxHealth=mad.currentHealth=h;mad.currentBlock=0;mad.powers.clear();
                mad.powers.add(new AngryPower(mad,row.get("stacks").getAsInt()));
                int starting=row.get("str_before").getAsInt();if(starting!=0)mad.powers.add(new StrengthPower(mad,starting));
                JsonArray types=row.getAsJsonArray("per_hit_types"),losses=row.getAsJsonArray("positive_hp_losses"),hits=new JsonArray();
                for(int j=0;j<types.size();j++){
                    int loss=losses.get(j).getAsInt();DamageInfo.DamageType type=DamageInfo.DamageType.valueOf(types.get(j).getAsString());
                    int before=mad.currentHealth;int prior=strength(mad);
                    mad.damage(new DamageInfo(p,loss,type));
                    if(mad.currentHealth!=before-loss)throw new IllegalStateException("retail HP differs");
                    int q=0;
                    while(!queue.q.isEmpty()){
                        AbstractGameAction a=queue.q.remove(0);
                        if(++q>120)throw new IllegalStateException("action cycle");
                        if(a instanceof ApplyPowerAction || a instanceof RemoveSpecificPowerAction){
                            for(int tick=0;tick<600 && !a.isDone;tick++)a.update();
                            if(!a.isDone)throw new IllegalStateException("retail power did not settle");
                        }
                    }
                    JsonArray hit=new JsonArray();hit.add(before);hit.add(mad.currentHealth);hit.add(prior);hit.add(strength(mad));hit.add(mad.isDying);hits.add(hit);
                }
                JsonObject result=new JsonObject();result.add("index",row.get("index"));result.addProperty("strength",strength(mad));result.addProperty("is_dying",mad.isDying);result.add("hits",hits);
                results.add(result);
                if(!mad.isDying||strength(mad)!=row.get("expected").getAsInt())throw new IllegalStateException("retail lethal result differs "+result);
            }
            output.addProperty("status","settled");
        }catch(Throwable ex){output.addProperty("status","failed");output.addProperty("error",ex.toString());ex.printStackTrace();}
        save(root,output);
    }
}
