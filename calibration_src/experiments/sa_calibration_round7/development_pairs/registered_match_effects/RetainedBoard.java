package r7.witness;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.events.shrines.GremlinMatchGame;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.EventRoom;

/** Restore only the position immediately before the retail event creates its board. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class RetainedBoard {
    static boolean installed;
    public static void Postfix(NeowRoom room) throws Exception {
        String path=System.getProperty("spire.r7.matchPosition");
        if(installed||path==null)return;
        JsonObject j=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(path)),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null||Settings.seed.longValue()!=Long.parseUnsignedLong(j.get("seed").getAsString()))throw new IllegalStateException("seed mismatch");
        installed=true;
        AbstractPlayer p=AbstractDungeon.player;
        p.masterDeck.group.clear();
        for(JsonElement e:j.getAsJsonArray("deck")) {
            JsonArray pair=e.getAsJsonArray();
            p.masterDeck.group.add(CardLibrary.getCopy(pair.get(0).getAsString(),pair.get(1).getAsInt(),0));
        }
        p.relics.clear();
        for(JsonElement e:j.getAsJsonArray("held")) {
            JsonArray row=e.getAsJsonArray();
            AbstractRelic relic=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+row.get(0).getAsString()).newInstance();
            relic.counter=row.get(1).getAsInt()-1;
            p.relics.add(relic);
        }
        JsonArray belt=j.getAsJsonArray("potions");
        p.potionSlots=belt.size();p.potions.clear();
        for(int i=0;i<belt.size();i++) {
            p.potions.add(new PotionSlot(i));
            if(!belt.get(i).isJsonNull())p.obtainPotion(i,(AbstractPotion)Class.forName("com.megacrit.cardcrawl.potions."+belt.get(i).getAsString()).newInstance());
        }
        JsonArray keys=j.getAsJsonArray("keys");
        Settings.hasRubyKey=keys.get(0).getAsInt()!=0;Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0;Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        JsonArray stats=j.getAsJsonArray("hp");
        p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
        AbstractDungeon.floorNum=j.get("floor").getAsInt();
        AbstractDungeon.actNum=j.get("act").getAsInt();
        JsonArray rng=j.getAsJsonArray("card_rng");
        AbstractDungeon.cardRng=new Random(1L);
        AbstractDungeon.cardRng.random.setState(Long.parseUnsignedLong(rng.get(0).getAsString()),Long.parseUnsignedLong(rng.get(1).getAsString()));
        AbstractDungeon.cardRng.counter=rng.get(2).getAsInt();
        AbstractDungeon.miscRng=new Random(Settings.seed+AbstractDungeon.floorNum);
        AbstractDungeon.overlayMenu.proceedButton.hide();AbstractDungeon.getCurrMapNode().room=new EventRoom();
        AbstractDungeon.getCurrRoom().event=new GremlinMatchGame();
        AbstractDungeon.getCurrRoom().event.onEnterRoom();
    }
}
