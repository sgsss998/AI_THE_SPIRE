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
public class AugmentPosition {
    static boolean installed;
    static Path plan;
    @SpirePatch(clz=CardCrawlGame.class,method="update") public static class Trace {
        static String prior="";
        public static void Postfix() throws Exception {
            if(plan==null || AbstractDungeon.player==null || AbstractDungeon.miscRng==null)return;
            Random r=AbstractDungeon.miscRng;
            String state=Long.toUnsignedString(r.random.getState(0))+","+Long.toUnsignedString(r.random.getState(1))+","+r.counter;
            if(state.equals(prior))return;
            Path temp=plan.resolveSibling("trace.tmp");
            Files.write(temp,state.getBytes("UTF-8"));
            Files.move(temp,plan.resolveSibling("trace"),StandardCopyOption.REPLACE_EXISTING);
            prior=state;
        }
    }
    public static void Postfix(NeowRoom first) throws Exception {
        String file=System.getProperty("spire.r7.aug");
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
        AbstractDungeon.miscRng=new Random(1L);
        AbstractDungeon.miscRng.random.setState(Long.parseUnsignedLong(rng.get(0).getAsString()),Long.parseUnsignedLong(rng.get(1).getAsString()));
        AbstractDungeon.miscRng.counter=rng.get(2).getAsInt();
        AbstractDungeon.overlayMenu.proceedButton.hide();
        EventRoom room=new EventRoom();AbstractDungeon.getCurrMapNode().room=room;
        room.event=(AbstractEvent)Class.forName("com.megacrit.cardcrawl.events."+"city.DrugDealer").newInstance();
        room.event.onEnterRoom();
    }
}
