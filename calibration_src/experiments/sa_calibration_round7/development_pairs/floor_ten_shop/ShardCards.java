package r7.witness;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.RelicLibrary;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import java.nio.file.*;
import java.lang.reflect.Field;

@SpirePatch(clz=NeowRoom.class,method="update")
public class ShardCards {
    static boolean done;
    public static void Postfix(NeowRoom initial)throws Exception {
        if(done || Settings.seed==null)return;
        Path root=Paths.get(System.getProperty("spire.r7.shardcards"));
        JsonObject c=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("source")),"UTF-8")).getAsJsonObject();
        if(Settings.seed.longValue()!=Long.parseUnsignedLong(c.get("seed").getAsString()) || AbstractDungeon.ascensionLevel!=20)return;
        AbstractPlayer p=AbstractDungeon.player;if(p==null || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT)return;
        done=true;
        JsonArray stats=c.getAsJsonArray("stats");
        if(c.get("room").getAsInt()!=5)throw new IllegalArgumentException("Expected ordinary combat rewards");
        AbstractDungeon.floorNum=stats.get(3).getAsInt();AbstractDungeon.actNum=stats.get(4).getAsInt();
        p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
        p.relics.clear();
        for(JsonElement x:c.getAsJsonArray("held")) {
            JsonArray i=x.getAsJsonArray();AbstractRelic r=RelicLibrary.getRelic(i.get(0).getAsString()).makeCopy();
            r.counter=i.get(1).getAsInt()-1;p.relics.add(r);
        }
        AbstractDungeon.getCurrMapNode().room=new MonsterRoom();
        Random r=new Random(1L);JsonArray words=c.getAsJsonArray("card_start");
        r.random.setState(Long.parseUnsignedLong(words.get(0).getAsString()),Long.parseUnsignedLong(words.get(1).getAsString()));
        r.counter=words.get(2).getAsInt();AbstractDungeon.cardRng=r;
        Field bias=AbstractDungeon.class.getDeclaredField("cardBlizzRandomizer");bias.setAccessible(true);
        bias.setInt(null,c.get("bias_start").getAsInt());
        JsonArray offered=new JsonArray();
        for(AbstractCard card:AbstractDungeon.getRewardCards()) {
            JsonArray face=new JsonArray();face.add(card.cardID);face.add(card.timesUpgraded);face.add(card.color.name());offered.add(face);
        }
        JsonObject out=new JsonObject();out.addProperty("status","settled");out.add("cards",offered);
        JsonArray end=new JsonArray();end.add(Long.toUnsignedString(r.random.getState(0)));end.add(Long.toUnsignedString(r.random.getState(1)));end.add(r.counter);
        out.add("card_end",end);out.addProperty("bias_end",bias.getInt(null));
        Path tmp=root.resolve("probe.tmp");Files.write(tmp,new Gson().toJson(out).getBytes("UTF-8"));Files.move(tmp,root.resolve("result"),StandardCopyOption.REPLACE_EXISTING);
    }
}
