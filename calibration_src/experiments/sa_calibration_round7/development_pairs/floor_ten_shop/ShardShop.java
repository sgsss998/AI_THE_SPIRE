package r7.witness;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.ShopRoom;
import com.megacrit.cardcrawl.shop.ShopScreen;
import java.lang.reflect.Field;
import java.nio.file.*;
import java.util.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ShardShop {
    static Path root;static int stage;
    static Random rng(JsonArray a) {
        Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(a.get(0).getAsString()),Long.parseUnsignedLong(a.get(1).getAsString()));
        r.counter=a.get(2).getAsInt();return r;
    }
    static JsonArray words(Random r){
        JsonArray a=new JsonArray();a.add(Long.toUnsignedString(r.random.getState(0)));
        a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);return a;
    }
    static Field field(Class<?> k,String n)throws Exception{
        Field f=k.getDeclaredField(n);f.setAccessible(true);return f;
    }
    static ArrayList<String> pool(JsonArray values){
        ArrayList<String> result=new ArrayList<>();for(JsonElement el:values)result.add(el.getAsString());return result;
    }
    static void witness(AbstractPlayer p)throws Exception{
        JsonObject facts=new JsonObject();
        facts.addProperty("gold",p.gold);facts.addProperty("max_orbs",p.masterMaxOrbs);
        AbstractRelic bank=p.getRelic("MawBank");
        facts.addProperty("bank_active",!bank.usedUp);facts.addProperty("bank_counter",bank.counter);
        facts.addProperty("prism",p.hasRelic("PrismaticShard"));facts.addProperty("room",AbstractDungeon.getCurrRoom().getClass().getSimpleName());
        facts.add("card",words(AbstractDungeon.cardRng));facts.add("merchant",words(AbstractDungeon.merchantRng));
        facts.add("potion",words(AbstractDungeon.potionRng));facts.add("relic",words(AbstractDungeon.relicRng));
        facts.addProperty("bias",field(AbstractDungeon.class,"cardBlizzRandomizer").getInt(null));
        String text=new Gson().toJson(facts);if(text.equals(last))return;last=text;
        Path temp=root.resolve("witness.tmp");Files.write(temp,text.getBytes("UTF-8"));Files.move(temp,root.resolve("witness"),StandardCopyOption.REPLACE_EXISTING);
    }
    static String last="";
    public static void Postfix(AbstractDungeon ignored)throws Exception{
        if(Settings.seed==null || AbstractDungeon.currMapNode==null)return;
        AbstractPlayer p=AbstractDungeon.player;if(p==null)return;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            root=Paths.get(System.getProperty("spire.r7.prism"));
            JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("start")),"UTF-8")).getAsJsonObject();
            if(Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString()) ||
               AbstractDungeon.ascensionLevel!=20 || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT)return;
            stage=1;JsonArray stats=cfg.getAsJsonArray("approach");JsonObject src=cfg.getAsJsonObject("position");
            p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
            AbstractDungeon.floorNum=stats.get(3).getAsInt();AbstractDungeon.actNum=stats.get(4).getAsInt();
            p.relics.clear();for(JsonElement el:cfg.getAsJsonArray("held")){
                JsonArray pair=el.getAsJsonArray();AbstractRelic relic=RelicLibrary.getRelic(pair.get(0).getAsString()).makeCopy();
                relic.counter=pair.get(1).getAsInt()-1;p.relics.add(relic);
            }
            p.masterDeck.clear();for(JsonElement el:cfg.getAsJsonArray("deck")){
                JsonArray row=el.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(row.get(0).getAsString(),row.get(1).getAsInt(),0));
            }
            if(p.getRelic("MawBank")==null || src.get("bank").getAsInt()!=1)throw new IllegalStateException("Expected active bank");
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.commonRelicPool=pool(src.getAsJsonArray("common"));AbstractDungeon.uncommonRelicPool=pool(src.getAsJsonArray("uncommon"));
            AbstractDungeon.rareRelicPool=pool(src.getAsJsonArray("rare"));AbstractDungeon.shopRelicPool=pool(src.getAsJsonArray("shop"));
            AbstractDungeon.cardRng=rng(src.getAsJsonArray("card"));AbstractDungeon.merchantRng=rng(src.getAsJsonArray("merchant"));
            AbstractDungeon.potionRng=rng(src.getAsJsonArray("potion"));AbstractDungeon.relicRng=rng(src.getAsJsonArray("relic"));
            field(AbstractDungeon.class,"cardBlizzRandomizer").setInt(null,src.get("bias").getAsInt());
            field(ShopScreen.class,"purgeCost").setInt(null,75+25*src.get("purges").getAsInt());
            JsonArray destination=cfg.getAsJsonArray("stats");
            MapRoomNode node=AbstractDungeon.map.get(destination.get(11).getAsInt()).get(destination.get(10).getAsInt());
            node.room=new ShopRoom();AbstractDungeon.nextRoom=node;
            CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        if(stage==1 && AbstractDungeon.getCurrRoom() instanceof ShopRoom)witness(p);
    }
}
