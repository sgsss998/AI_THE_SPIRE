package r7.eventcards;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.EventRoom;
import com.megacrit.cardcrawl.events.AbstractEvent;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.screens.select.GridCardSelectScreen;

/** Restore the retained inventory, bottle target and event RNG before opening the original event. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class LibraryPosition {
    static boolean installed;
    static boolean captured;
    static Path plan;
    @SpirePatch(clz=CardCrawlGame.class,method="update") public static class Trace {
        public static void Postfix() throws Exception {
            if(plan==null || captured || AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.GRID)return;
            GridCardSelectScreen g=AbstractDungeon.gridSelectScreen;
            if(g==null || g.targetGroup==null || g.targetGroup.size()!=20)return;
            JsonObject out=new JsonObject();JsonArray words=new JsonArray();Random r=AbstractDungeon.cardRng;
            words.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(0))));words.add(new JsonPrimitive(Long.toUnsignedString(r.random.getState(1))));words.add(new JsonPrimitive(r.counter));
            java.lang.reflect.Field blizz=AbstractDungeon.class.getDeclaredField("cardBlizzRandomizer");blizz.setAccessible(true);words.add(new JsonPrimitive(blizz.getInt(null)));out.add("random",words);
            out.addProperty("cancel_hidden",AbstractDungeon.overlayMenu.cancelButton.isHidden);
            out.addProperty("selected",g.selectedCards.size());out.addProperty("confirm_screen",g.confirmScreenUp);
            JsonArray order=new JsonArray();for(AbstractCard c:g.targetGroup.group){JsonArray row=new JsonArray();row.add(new JsonPrimitive(c.cardID));row.add(new JsonPrimitive(c.timesUpgraded));row.add(new JsonPrimitive(c.uuid.toString()));order.add(row);}out.add("physical",order);
            Path tmp=plan.resolveSibling("trace.tmp");Files.write(tmp,out.toString().getBytes("UTF-8"));Files.move(tmp,plan.resolveSibling("trace"),StandardCopyOption.REPLACE_EXISTING);captured=true;
        }
    }
    public static void Postfix(NeowRoom first) throws Exception {
        String file=System.getProperty("spire.r7.library");
        if(installed || file==null)return;
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(file)),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null || Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString()))
            throw new IllegalStateException("wrong native seed");
        installed=true;plan=Paths.get(file);
        AbstractPlayer p=AbstractDungeon.player;
        JsonArray stats=cfg.getAsJsonArray("stats"),keys=cfg.getAsJsonArray("keys"),belt=cfg.getAsJsonArray("belt");
        AbstractDungeon.floorNum=stats.get(3).getAsInt();AbstractDungeon.actNum=stats.get(4).getAsInt();
        p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();
        Settings.hasRubyKey=keys.get(0).getAsInt()!=0;Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0;Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        p.masterDeck.group.clear();
        for(JsonElement el:cfg.getAsJsonArray("deck")){
            JsonArray c=el.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
        p.relics.clear();
        for(JsonElement el:cfg.getAsJsonArray("held")){
            JsonArray entry=el.getAsJsonArray();
            AbstractRelic r=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+entry.get(0).getAsString()).newInstance();
            p.relics.add(r);int n=entry.get(1).getAsInt(); r.setCounter(r instanceof Matryoshka && n==0?-2:n-1);
            if (r instanceof BottledFlame || r instanceof BottledLightning || r instanceof BottledTornado){
                int type=r instanceof BottledFlame?0:r instanceof BottledLightning?1:2;
                AbstractCard card=p.masterDeck.group.get(cfg.getAsJsonArray("refs").get(type).getAsInt()-1);
                if(type==0){card.inBottleFlame=true;((BottledFlame)r).card=card;}
                if(type==1){card.inBottleLightning=true;((BottledLightning)r).card=card;}
                if(type==2){card.inBottleTornado=true;((BottledTornado)r).card=card;}
            }}
        p.potions.clear();p.potionSlots=belt.size();
        for(int i=0;i<belt.size();i++){
            p.potions.add(new PotionSlot(i));
            if(!belt.get(i).isJsonNull())p.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));
        }
        JsonArray rng=cfg.getAsJsonArray("rng");
        AbstractDungeon.cardRng=new Random(1L);
        AbstractDungeon.cardRng.random.setState(Long.parseUnsignedLong(rng.get(0).getAsString()),Long.parseUnsignedLong(rng.get(1).getAsString()));
        AbstractDungeon.cardRng.counter=rng.get(2).getAsInt();
        java.lang.reflect.Field blizz=AbstractDungeon.class.getDeclaredField("cardBlizzRandomizer");blizz.setAccessible(true);blizz.setInt(null,rng.get(3).getAsInt());
        AbstractDungeon.overlayMenu.proceedButton.hide();
        EventRoom room=new EventRoom();AbstractDungeon.getCurrMapNode().room=room;
        room.event=(AbstractEvent)Class.forName("com.megacrit.cardcrawl.events."+"city.TheLibrary").newInstance();
        room.event.onEnterRoom();
    }
}
