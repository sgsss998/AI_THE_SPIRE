package r7.registeredbell;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.rooms.TreasureRoomBoss;
import com.megacrit.cardcrawl.random.Random;
import java.util.*;
import java.nio.file.*;

/** Restore pre-chest inputs. The game constructs the BossChest, chooses all six offers and handles every reward. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class BellRoom {
    static boolean started;static Path root;static String old="";static IdentityHashMap<Object,Integer> objects=new IdentityHashMap<>();
    static ArrayList<String> pool(JsonObject pools,String key){
        ArrayList<String> ids=new ArrayList<>();for(JsonElement s:pools.getAsJsonArray(key))ids.add(s.getAsString());return ids;
    }
    static int id(Object item){
        if(!objects.containsKey(item))objects.put(item,objects.size()+1);
        return objects.get(item);
    }
    static JsonArray relic(AbstractRelic relic){
        JsonArray row=new JsonArray();row.add(relic.relicId);row.add(relic.counter);row.add(id(relic));return row;
    }
    static JsonArray relics(Iterable<AbstractRelic> all){
        JsonArray rows=new JsonArray();for(AbstractRelic r:all)rows.add(relic(r));return rows;
    }
    public static void Postfix(NeowRoom ignored)throws Exception {
        if(started)return;
        root=Paths.get(System.getProperty("r7.bell"));JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("plan")),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null||Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString()))throw new IllegalStateException("Different seed");
        started=true;AbstractPlayer p=AbstractDungeon.player;
        JsonArray stats=cfg.getAsJsonArray("stats");p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
        AbstractDungeon.floorNum=17;AbstractDungeon.actNum=stats.get(4).getAsInt();p.healthBarUpdatedEvent();
        p.masterDeck.clear();for(JsonElement item:cfg.getAsJsonArray("deck")){
            JsonArray row=item.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(row.get(0).getAsString(),row.get(1).getAsInt(),0));
        }
        p.relics.clear();for(JsonElement item:cfg.getAsJsonArray("held")){
            JsonArray r=item.getAsJsonArray();AbstractRelic relic=RelicLibrary.getRelic(r.get(0).getAsString()).makeCopy();relic.counter=r.get(1).getAsInt();p.relics.add(relic);
        }
        p.potions.clear();p.potionSlots=cfg.getAsJsonArray("belt").size();for(int j=0;j<p.potionSlots;j++)p.potions.add(new PotionSlot(j));
        JsonArray keys=cfg.getAsJsonArray("keys");Settings.hasRubyKey=keys.get(0).getAsInt()!=0;Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0;Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        JsonObject inputs=cfg.getAsJsonObject("pools");
        AbstractDungeon.bossRelicPool=pool(inputs,"boss");AbstractDungeon.commonRelicPool=pool(inputs,"common");
        AbstractDungeon.uncommonRelicPool=pool(inputs,"uncommon");AbstractDungeon.rareRelicPool=pool(inputs,"rare");
        JsonArray words=cfg.getAsJsonArray("rng");Random rng=new Random(1L);rng.random.setState(Long.parseUnsignedLong(words.get(0).getAsString()),Long.parseUnsignedLong(words.get(1).getAsString()));rng.counter=words.get(2).getAsInt();AbstractDungeon.relicRng=rng;
        AbstractDungeon.closeCurrentScreen();AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
        TreasureRoomBoss room=new TreasureRoomBoss();AbstractDungeon.getCurrMapNode().room=room;room.onPlayerEntry();
        room.chest.open(false);room.chest.isOpen=true;
    }
    @SpirePatch(clz=CardCrawlGame.class,method="update")
    public static class ReadObjects {
        public static void Postfix()throws Exception{
            if(!started||AbstractDungeon.player==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
            JsonObject out=new JsonObject();out.addProperty("screen",AbstractDungeon.screen.name());out.addProperty("act",AbstractDungeon.actNum);
            if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.FTUE && AbstractDungeon.ftue!=null){
                java.lang.reflect.Field field=com.megacrit.cardcrawl.ui.FtueTip.class.getDeclaredField("button");field.setAccessible(true);
                com.megacrit.cardcrawl.ui.buttons.GotItButton button=(com.megacrit.cardcrawl.ui.buttons.GotItButton)field.get(AbstractDungeon.ftue);
                JsonArray hit=new JsonArray();hit.add(button.hb.cX/Settings.scale);hit.add((Settings.HEIGHT-button.hb.cY)/Settings.scale);out.add("dismiss",hit);
            }
            out.add("owned",relics(AbstractDungeon.player.relics));JsonArray shelf=new JsonArray();
            if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.BOSS_REWARD)shelf=relics(AbstractDungeon.bossRelicScreen.relics);
            if(AbstractDungeon.screen==AbstractDungeon.CurrentScreen.COMBAT_REWARD)
                for(RewardItem r:AbstractDungeon.combatRewardScreen.rewards)if(r.relic!=null)shelf.add(relic(r.relic));
            out.add("shelf",shelf);
            JsonArray keys=new JsonArray();keys.add(Settings.hasRubyKey);keys.add(Settings.hasEmeraldKey);keys.add(Settings.hasSapphireKey);out.add("keys",keys);
            JsonObject pools=new JsonObject();Gson gson=new Gson();
            pools.add("boss",gson.toJsonTree(AbstractDungeon.bossRelicPool));pools.add("common",gson.toJsonTree(AbstractDungeon.commonRelicPool));
            pools.add("uncommon",gson.toJsonTree(AbstractDungeon.uncommonRelicPool));pools.add("rare",gson.toJsonTree(AbstractDungeon.rareRelicPool));
            out.add("pools",pools);String data=out.toString();if(data.equals(old))return;old=data;
            Path tmp=root.resolve("objects.tmp");Files.write(tmp,data.getBytes("UTF-8"));Files.move(tmp,root.resolve("objects"),StandardCopyOption.REPLACE_EXISTING);
        }
    }
}
