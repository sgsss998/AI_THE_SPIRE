package r7.witness;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import java.nio.file.*;
import java.util.*;
import java.lang.reflect.Field;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.rewards.chests.AbstractChest;
import com.megacrit.cardcrawl.rooms.TreasureRoom;
import com.megacrit.cardcrawl.random.Random;

@SpirePatch(clz=NeowRoom.class, method="update")
public class RecoveredOffer {
    static boolean installed;
    static Path config;
    static Random rng(JsonArray a) {
        Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(a.get(0).getAsString()),Long.parseUnsignedLong(a.get(1).getAsString()));
        r.counter=a.get(2).getAsInt();return r;
    }
    static JsonArray words(Random r){
        JsonArray a=new JsonArray();a.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(0))));
        a.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(1))));a.add(new JsonPrimitive(r.counter));return a;
    }
    static ArrayList<String> pool(JsonObject obj,String key){
        ArrayList<String> out=new ArrayList<>();for(JsonElement v:obj.getAsJsonArray(key))out.add(v.getAsString());return out;
    }
    static Field field(String name) throws Exception {Field f=AbstractChest.class.getDeclaredField(name);f.setAccessible(true);return f;}
    static void traceChest(AbstractChest chest,AbstractPlayer p) throws Exception {
        JsonObject result=new JsonObject();result.add("relic",words(AbstractDungeon.relicRng));result.add("treasure",words(AbstractDungeon.treasureRng));
        result.add("common",new Gson().toJsonTree(AbstractDungeon.commonRelicPool));result.add("uncommon",new Gson().toJsonTree(AbstractDungeon.uncommonRelicPool));
        result.add("rare",new Gson().toJsonTree(AbstractDungeon.rareRelicPool));result.addProperty("doll",p.getRelic("Matryoshka").counter);
        Files.write(config.resolveSibling("chest_trace"),new Gson().toJson(result).getBytes("UTF-8"));
    }
    @SpirePatch(clz=CardCrawlGame.class,method="update") public static class Keys {
        static String prev="";
        public static void Postfix() throws Exception {
            if(config==null)return;String v="["+Settings.hasRubyKey+","+Settings.hasEmeraldKey+","+Settings.hasSapphireKey+"]";
            if(prev.equals(v))return;prev=v;Path tmp=config.resolveSibling("key.tmp");
            Files.write(tmp,v.getBytes("UTF-8"));Files.move(tmp,config.resolveSibling("keys"),StandardCopyOption.REPLACE_EXISTING);
        }
    }
    static AbstractCard card(JsonElement e) {
        JsonArray pair=e.getAsJsonArray();
        return CardLibrary.getCopy(pair.get(0).getAsString(),pair.get(1).getAsInt(),0);
    }
    public static void Postfix(NeowRoom neow) throws Exception {
        String file=System.getProperty("spire.r7.recovered");
        if(installed || file==null) return;
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(file)),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null || Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString())) throw new IllegalStateException("seed mismatch");
        installed=true;config=Paths.get(file);
        AbstractPlayer player=AbstractDungeon.player;
        JsonArray stats=cfg.getAsJsonArray("stats");
        player.currentHealth=stats.get(0).getAsInt(); player.maxHealth=stats.get(1).getAsInt(); player.gold=stats.get(2).getAsInt();
        AbstractDungeon.floorNum=stats.get(3).getAsInt();
        player.masterDeck.group.clear();
        for(JsonElement e:cfg.getAsJsonArray("deck")) player.masterDeck.group.add(card(e));
        player.relics.clear();
        for(JsonElement e:cfg.getAsJsonArray("held")) {
            JsonArray pair=e.getAsJsonArray();
            AbstractRelic relic=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+pair.get(0).getAsString()).newInstance();
            relic.counter=pair.get(1).getAsInt()-1;
            player.relics.add(relic);
        }
        JsonArray belt=cfg.getAsJsonArray("belt");
        for(int i=0;i<belt.size();i++) if(!belt.get(i).isJsonNull()) player.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));
        JsonArray keys=cfg.getAsJsonArray("keys");
        Settings.hasRubyKey=keys.get(0).getAsInt()!=0; Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0; Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        AbstractDungeon.actNum=stats.get(4).getAsInt();
        if(cfg.has("chest")){
            JsonObject setup=cfg.getAsJsonObject("chest"),before=setup.getAsJsonObject("before"),pools=before.getAsJsonObject("pools");
            TreasureRoom room=new TreasureRoom();AbstractDungeon.getCurrMapNode().room=room;
            AbstractChest chest=(AbstractChest)Class.forName("com.megacrit.cardcrawl.rewards.chests."+setup.get("size").getAsString()).newInstance();
            field("goldReward").setBoolean(chest,setup.get("has_gold").getAsBoolean());
            Field tier=field("relicReward");tier.set(chest,Enum.valueOf((Class)tier.getType(),setup.get("tier").getAsString()));
            room.chest=chest;room.rewards.clear();room.phase=AbstractRoom.RoomPhase.COMPLETE;room.isBattleOver=true;room.rewardTime=true;
            AbstractDungeon.commonRelicPool=pool(pools,"common");AbstractDungeon.uncommonRelicPool=pool(pools,"uncommon");AbstractDungeon.rareRelicPool=pool(pools,"rare");
            AbstractDungeon.relicRng=rng(before.getAsJsonArray("relic"));AbstractDungeon.treasureRng=rng(before.getAsJsonArray("treasure"));
            chest.open(false);chest.isOpen=true;traceChest(chest,player);AbstractDungeon.combatRewardScreen.open();Keys.Postfix();return;
        }
        MonsterRoom room=new MonsterRoom();
        AbstractDungeon.getCurrMapNode().room=room;
        room.phase=AbstractRoom.RoomPhase.COMPLETE; room.isBattleOver=true; room.rewardTime=true;
        if(!cfg.get("gold").isJsonNull()) room.rewards.add(new RewardItem(cfg.get("gold").getAsInt()));
        room.rewards.add(new RewardItem(PotionHelper.getPotion(cfg.get("reward_potion").getAsString())));
        AbstractDungeon.combatRewardScreen.open();Keys.Postfix();
        for(RewardItem reward:AbstractDungeon.combatRewardScreen.rewards) if(reward.type==RewardItem.RewardType.CARD) {
            reward.cards.clear();
            for(JsonElement e:cfg.getAsJsonArray("cards")) reward.cards.add(card(e));
        }
    }
}
