package r7.shopacquisitions;

import com.badlogic.gdx.math.MathUtils;
import com.badlogic.gdx.math.RandomXS128;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.DollysMirror;
import com.megacrit.cardcrawl.vfx.cardManip.ShowCardAndObtainEffect;
import java.nio.file.*;

public class MirrorProcess {
    static JsonObject record;
    static boolean tracking;
    static JsonArray words() {
        RandomXS128 rng=(RandomXS128)MathUtils.random;
        JsonArray w=new JsonArray();
        for(int j=0;j<2;j++) w.add(Long.toUnsignedString(rng.getState(j)));
        return w;
    }
    static void save() throws Exception {
        Path path=Paths.get(System.getProperty("r7.mirrorProbe"));
        Path tmp=path.resolveSibling("mirror-next");
        Files.write(tmp,record.toString().getBytes("UTF-8"));
        Files.move(tmp,path,StandardCopyOption.REPLACE_EXISTING);
    }
    @SpirePatch(clz=DollysMirror.class,method="update")
    public static class Chosen {
        public static void Prefix(DollysMirror __instance) throws Exception {
            if(record!=null || AbstractDungeon.gridSelectScreen.selectedCards.size()!=1)return;
            String[] seed=System.getProperty("r7.choiceWords").split(",");
            ((RandomXS128)MathUtils.random).setState(Long.parseUnsignedLong(seed[0]),Long.parseUnsignedLong(seed[1]));
            AbstractCard c=AbstractDungeon.gridSelectScreen.selectedCards.get(0);
            tracking=true;record=new JsonObject();record.add("before",words());
            record.addProperty("card",c.cardID);record.addProperty("uid",c.uuid.toString());
            record.addProperty("deck_before",AbstractDungeon.player.masterDeck.size());
        }
        public static void Postfix() throws Exception {
            if(!tracking)return;
            tracking=false;record.add("after_copy_queued",words());save();
        }
    }
    @SpirePatch(clz=ShowCardAndObtainEffect.class,method="update")
    public static class Acquired {
        static boolean active;
        public static void Prefix() {
            active=record!=null && !record.has("acquired") && AbstractDungeon.player.masterDeck.size()==record.get("deck_before").getAsInt();
            if(active)record.add("before_effect_update",words());
        }
        public static void Postfix() throws Exception {
            if(!active || AbstractDungeon.player.masterDeck.size()!=record.get("deck_before").getAsInt()+1)return;
            active=false;record.add("acquired",words());record.addProperty("hp",AbstractDungeon.player.currentHealth);save();
        }
    }
}
