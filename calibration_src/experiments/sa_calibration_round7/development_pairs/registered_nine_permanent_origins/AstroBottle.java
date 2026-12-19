package r7.eventcards;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.relics.BottledFlame;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.google.gson.*;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class AstroBottle {
    static String last;
    public static void Postfix(AbstractDungeon instance) throws Exception {
        String path=System.getProperty("spire.r7.eventcards");
        if(path==null || !EventPosition.installed || AbstractDungeon.player==null)return;
        JsonObject state=new JsonObject();
        JsonArray flags=new JsonArray();
        int index=0;
        for(AbstractCard c:AbstractDungeon.player.masterDeck.group){
            if(c.inBottleFlame)flags.add(new JsonPrimitive(index));
            ++index;
        }
        state.add("flagged",flags);state.addProperty("screen",AbstractDungeon.screen.name());
        for(AbstractRelic r:AbstractDungeon.player.relics){
            if(r instanceof BottledFlame){
                AbstractCard c=((BottledFlame)r).card;
                state.addProperty("held",r.relicId);state.addProperty("pointer",c==null?"none":c.uuid.toString());
                state.addProperty("pointer_index",AbstractDungeon.player.masterDeck.group.indexOf(c));
                state.addProperty("face",c==null?"none":c.cardID);
            }
        }
        String text=state.toString();if(text.equals(last))return;last=text;
        Path dst=Paths.get(path).resolveSibling("bottle_observer");Path temp=dst.resolveSibling("bottle_observer.tmp");
        Files.write(temp,text.getBytes("UTF-8"));Files.move(temp,dst,StandardCopyOption.REPLACE_EXISTING);
    }
}
