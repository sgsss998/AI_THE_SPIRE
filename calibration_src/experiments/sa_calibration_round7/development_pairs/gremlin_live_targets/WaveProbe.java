package r7.secondleader;
import java.nio.file.*;
import java.lang.reflect.Field;
import java.util.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.actions.unique.SummonGremlinAction;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.green.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.GremlinLeader;
import com.megacrit.cardcrawl.powers.PoisonPower;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class WaveProbe {
    static final IdentityHashMap<AbstractMonster,Integer> ids=new IdentityHashMap<>();
    static final Gson gson=new Gson();
    static int planned=7;
    static final HashMap<Integer,JsonArray> sampled=new HashMap<>();
    static int serial(AbstractMonster m) {
        if(!ids.containsKey(m))ids.put(m,ids.size());
        return ids.get(m);
    }
    static JsonArray pairs(MonsterGroup group,ArrayList<AbstractMonster> alive,int count) {
        MonsterGroup compact=new MonsterGroup(alive.toArray(new AbstractMonster[0]));
        Random full=new Random(61714L+count), cropped=new Random(61714L+count);
        JsonArray result=new JsonArray();
        for(int i=0;i<64;i++){
            AbstractMonster one=group.getRandomMonster(null,true,full), two=compact.getRandomMonster(null,true,cropped);
            JsonArray pair=new JsonArray();pair.add(serial(one));pair.add(serial(two));result.add(pair);
        }
        if(full.counter!=64 || cropped.counter!=64 || full.random.getState(0)!=cropped.random.getState(0) ||
                full.random.getState(1)!=cropped.random.getState(1))throw new IllegalStateException("RNG changed with compaction");
        return result;
    }
    public static void Postfix(AbstractDungeon d)throws Exception {
        if(FixtureLeader.stage<2 || FixtureLeader.config==null || AbstractDungeon.getCurrRoom()==null)return;
        AbstractRoom room=AbstractDungeon.getCurrRoom();MonsterGroup g=room.monsters;
        if(g==null || g.monsters.size()!=planned || !(g.monsters.get(planned-1) instanceof GremlinLeader))return;
        AbstractPlayer p=AbstractDungeon.player;
        ArrayList<AbstractMonster> alive=new ArrayList<>();JsonArray actors=new JsonArray();
        for(AbstractMonster m:g.monsters){
            JsonObject x=new JsonObject();x.addProperty("object",serial(m));x.addProperty("id",m.id);x.addProperty("hp",m.currentHealth);
            x.addProperty("max",m.maxHealth);x.addProperty("block",m.currentBlock);x.addProperty("dying",m.isDying);
            x.addProperty("dead",m.isDeadOrEscaped());x.addProperty("half_dead",m.halfDead);
            x.addProperty("poison",m.hasPower(PoisonPower.POWER_ID)?m.getPower(PoisonPower.POWER_ID).amount:0);actors.add(x);
            if(!m.isDeadOrEscaped()&&!m.halfDead)alive.add(m);
        }
        if(alive.size()>1 && !sampled.containsKey(planned))sampled.put(planned,pairs(g,alive,planned));
        if(!sampled.containsKey(planned))return;
        JsonObject data=new JsonObject();data.add("actors",actors);
        Random cardRng=AbstractDungeon.cardRandomRng;JsonArray words=new JsonArray();words.add(cardRng.counter);
        words.add(Long.toUnsignedString(cardRng.random.getState(0)));words.add(Long.toUnsignedString(cardRng.random.getState(1)));data.add("card_rng",words);data.add("random_pairs",sampled.get(planned));
        Path config=FixtureLeader.config,tmp=config.resolveSibling("wave.tmp"),out=config.resolveSibling("wave");
        Files.write(tmp,gson.toJson(data).getBytes("UTF-8"));Files.move(tmp,out,StandardCopyOption.REPLACE_EXISTING);
        Path trigger=config.resolveSibling("advance");if(!Files.exists(trigger))return;
        if(Integer.parseInt(new String(Files.readAllBytes(trigger),"UTF-8"))!=planned)return;
        Files.delete(trigger);
        GremlinLeader boss=(GremlinLeader)g.monsters.get(planned-1);
        Field f=GremlinLeader.class.getDeclaredField("gremlins");f.setAccessible(true);
        AbstractMonster[] slots=(AbstractMonster[])f.get(boss);
        for(int i=0;i<2;i++)if(slots[i]!=null&&!slots[i].isDeadOrEscaped()){
            slots[i].damage(new DamageInfo(p,999,DamageInfo.DamageType.HP_LOSS));
        }
        if(planned==7) {
            slots[2].currentHealth=8;boss.currentHealth=78;
            AbstractDungeon.aiRng=FixtureLeader.rng(FixtureLeader.cfg.getAsJsonArray("next_ai"));
            AbstractDungeon.monsterHpRng=FixtureLeader.rng(FixtureLeader.cfg.getAsJsonArray("next_hp"));
            AbstractDungeon.aiRng.random(99);
        }
        for(int i=0;i<2;i++)AbstractDungeon.actionManager.addToBottom(new SummonGremlinAction(slots));
        planned+=2;
        AbstractCard card=planned==9?new Strike_Green():(planned==11?new DaggerSpray():new BouncingFlask());
        p.hand.addToHand(card);p.hand.refreshHandLayout();p.hand.applyPowers();EnergyPanel.totalCount=9;
    }
}
