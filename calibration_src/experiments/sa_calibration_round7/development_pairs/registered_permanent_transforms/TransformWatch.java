package r7.transformwatch;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class, method="transformCard", paramtypez={AbstractCard.class,boolean.class,Random.class})
public class TransformWatch {
    static void record(String phase, AbstractCard source, boolean upgrade, Random random) throws Exception {
        String dest=System.getProperty("r7.transform.watch");
        if(dest==null || AbstractDungeon.player==null || AbstractDungeon.floorNum!=Integer.getInteger("r7.transform.floor",-1))return;
        JsonObject out=new JsonObject();
        out.addProperty("phase",phase);out.addProperty("uuid",source.uuid.toString());
        out.addProperty("face",source.cardID);out.addProperty("color",source.color.name());
        out.addProperty("upgrade_argument",upgrade);out.addProperty("uses_misc_rng",random==AbstractDungeon.miscRng);
        JsonArray bottles=new JsonArray();
        for(AbstractRelic relic:AbstractDungeon.player.relics){
            AbstractCard card=null;
            if(relic instanceof BottledFlame)card=((BottledFlame)relic).card;
            if(relic instanceof BottledLightning)card=((BottledLightning)relic).card;
            if(relic instanceof BottledTornado)card=((BottledTornado)relic).card;
            if(card!=null){
                JsonObject binding=new JsonObject();binding.addProperty("relic",relic.relicId);
                binding.addProperty("uuid",card.uuid.toString());binding.addProperty("face",card.cardID);
                binding.addProperty("position",AbstractDungeon.player.masterDeck.group.indexOf(card));
                bottles.add(binding);
            }
        }
        out.add("bottles",bottles);
        JsonArray state=new JsonArray();
        state.add(new JsonPrimitive(Long.toUnsignedString(random.random.getState(0))));
        state.add(new JsonPrimitive(Long.toUnsignedString(random.random.getState(1))));
        state.add(new JsonPrimitive(random.counter));out.add("rng",state);
        Files.write(Paths.get(dest),(out.toString()+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    public static void Prefix(AbstractCard c, boolean autoUpgrade, Random rng) throws Exception {record("before",c,autoUpgrade,rng);}
    public static void Postfix(AbstractCard c, boolean autoUpgrade, Random rng) throws Exception {record("after",c,autoUpgrade,rng);}
}
