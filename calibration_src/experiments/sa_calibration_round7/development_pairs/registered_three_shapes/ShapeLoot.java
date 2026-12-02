package r7.registeredshapes;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ShapeLoot {
    static boolean loaded;
    static Random read(JsonArray a){
        Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(a.get(0).getAsString()),Long.parseUnsignedLong(a.get(1).getAsString()));
        r.counter=a.get(2).getAsInt();return r;
    }
    public static void Prefix(AbstractDungeon dungeon)throws Exception{
        String dir=System.getProperty("r7.shapes");if(loaded || dir==null || !Files.exists(Paths.get(dir,"ready")))return;
        JsonObject q=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(dir,"plan")),"UTF-8")).getAsJsonObject().getAsJsonObject("loot");
        java.lang.reflect.Field chance=AbstractDungeon.class.getDeclaredField("cardUpgradedChance");chance.setAccessible(true);
        if(AbstractDungeon.actNum!=3||AbstractDungeon.ascensionLevel<12)throw new IllegalStateException("This original reward chance is for Beyond A12+");
        chance.setFloat(null,0.25f);AbstractDungeon.cardRng=read(q.getAsJsonArray("card"));AbstractDungeon.treasureRng=read(q.getAsJsonArray("treasure"));
        AbstractDungeon.potionRng=read(q.getAsJsonArray("potion"));
        java.lang.reflect.Field f=AbstractDungeon.class.getDeclaredField("cardBlizzRandomizer");f.setAccessible(true);f.setInt(null,q.get("rarity").getAsInt());
        AbstractRoom.blizzardPotionMod=q.get("potion_chance").getAsInt();
        loaded=true;Files.write(Paths.get(dir,"loot_ready"),new byte[]{1});
    }
}
