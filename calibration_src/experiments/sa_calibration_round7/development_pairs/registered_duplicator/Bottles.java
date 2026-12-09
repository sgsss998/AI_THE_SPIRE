package r7.duplicator;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.shrines.Duplicator;
import com.megacrit.cardcrawl.relics.*;
import java.nio.file.*;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class Bottles {
    static String last="";
    public static void Postfix() throws Exception {
        String name=System.getProperty("r7.duplicator.observe");
        if(name==null || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null ||
                !(AbstractDungeon.getCurrRoom().event instanceof Duplicator))return;
        JsonObject data=new JsonObject();JsonArray deck=new JsonArray();JsonObject bottles=new JsonObject();
        for(AbstractCard c:AbstractDungeon.player.masterDeck.group){
            JsonArray row=new JsonArray();row.add(new JsonPrimitive(c.uuid.toString()));
            row.add(new JsonPrimitive(c.inBottleFlame));row.add(new JsonPrimitive(c.inBottleLightning));
            row.add(new JsonPrimitive(c.inBottleTornado));row.add(new JsonPrimitive(c.misc));deck.add(row);
        }
        for(AbstractRelic relic:AbstractDungeon.player.relics){
            AbstractCard card=null;
            if(relic instanceof BottledFlame)card=((BottledFlame)relic).card;
            if(relic instanceof BottledLightning)card=((BottledLightning)relic).card;
            if(relic instanceof BottledTornado)card=((BottledTornado)relic).card;
            if(card!=null)bottles.addProperty(relic.relicId,card.uuid.toString());
        }
        data.add("deck",deck);data.add("bottles",bottles);
        data.addProperty("misc0",Long.toUnsignedString(AbstractDungeon.miscRng.random.getState(0)));
        data.addProperty("misc1",Long.toUnsignedString(AbstractDungeon.miscRng.random.getState(1)));
        data.addProperty("count",AbstractDungeon.miscRng.counter);
        String output=data.toString();if(output.equals(last))return;last=output;
        Path dest=Paths.get(name);Path tmp=dest.resolveSibling("duplicate-observer.tmp");
        Files.write(tmp,output.getBytes("UTF-8"));Files.move(tmp,dest,StandardCopyOption.REPLACE_EXISTING);
    }
}
