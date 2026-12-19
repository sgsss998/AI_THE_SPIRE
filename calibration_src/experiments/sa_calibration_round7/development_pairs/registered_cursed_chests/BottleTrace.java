package r7.witness;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import java.nio.file.*;

@SpirePatch(clz=CardCrawlGame.class,method="update")
public class BottleTrace {
    public static void Postfix() throws Exception {
        if(ClosedChest.folder==null||ClosedChest.tick%6!=0||AbstractDungeon.player==null)return;
        JsonArray slots=new JsonArray();int i=0;
        for(AbstractCard c:AbstractDungeon.player.masterDeck.group){
            if(c.inBottleFlame||c.inBottleLightning||c.inBottleTornado){
                JsonObject row=new JsonObject();row.addProperty("index",i);row.addProperty("id",c.cardID);
                row.addProperty("upgrades",c.timesUpgraded);slots.add(row);
            }
            i++;
        }
        Path dir=ClosedChest.folder;Files.write(dir.resolve("bottled.tmp"),slots.toString().getBytes("UTF-8"));
        Files.move(dir.resolve("bottled.tmp"),dir.resolve("bottled"),StandardCopyOption.REPLACE_EXISTING);
    }
}
