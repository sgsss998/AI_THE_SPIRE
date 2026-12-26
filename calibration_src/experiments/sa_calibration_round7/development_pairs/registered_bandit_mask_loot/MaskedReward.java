package r7.witness;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.MaskedBandits;
import com.megacrit.cardcrawl.events.RoomEventDialog;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import java.lang.reflect.Field;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class MaskedReward {
    static JsonObject config;
    static Path root;
    static int stage;
    static Random rng(JsonArray a) {
        Random r=new Random(1L);
        r.random.setState(Long.parseUnsignedLong(a.get(0).getAsString()),Long.parseUnsignedLong(a.get(1).getAsString()));
        r.counter=a.get(2).getAsInt();
        return r;
    }
    static JsonArray words(Random r){
        JsonArray a=new JsonArray();a.add(Long.toUnsignedString(r.random.getState(0)));
        a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);return a;
    }
    static Field field(String name)throws Exception {
        Field f=AbstractDungeon.class.getDeclaredField(name);f.setAccessible(true);return f;
    }
    static void record(AbstractRoom room)throws Exception {
        JsonObject data=new JsonObject();data.add("card",words(AbstractDungeon.cardRng));data.add("potion",words(AbstractDungeon.potionRng));
        data.addProperty("rarity",field("cardBlizzRandomizer").getInt(null));
        data.addProperty("potion_chance",AbstractRoom.blizzardPotionMod);
        data.add("misc",words(AbstractDungeon.miscRng));
        JsonArray keys=new JsonArray();keys.add(Settings.hasRubyKey);keys.add(Settings.hasEmeraldKey);keys.add(Settings.hasSapphireKey);
        data.add("source_keys",keys);
        Files.write(root.resolve("generated"),new Gson().toJson(data).getBytes("UTF-8"));
    }
    public static void Postfix(AbstractDungeon ignored)throws Exception {
        if (stage==3 || Settings.seed==null || AbstractDungeon.currMapNode==null) return;
        if (config==null) {
            root=Paths.get(System.getProperty("spire.r7.maskreward"));
            config=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("start")),"UTF-8")).getAsJsonObject();
        }
        if (Settings.seed.longValue()!=Long.parseUnsignedLong(config.get("seed").getAsString()))return;
        AbstractPlayer player=AbstractDungeon.player;AbstractRoom room=AbstractDungeon.getCurrRoom();
        if (player==null || player.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0 && room instanceof NeowRoom) {
            stage=1;JsonArray stats=config.getAsJsonArray("stats");
            AbstractDungeon.floorNum=stats.get(3).getAsInt();AbstractDungeon.actNum=2;
            field("cardUpgradedChance").setFloat(null,0.125f);
            JsonArray keys=config.getAsJsonArray("keys");
            Settings.hasRubyKey=keys.get(0).getAsBoolean();Settings.hasEmeraldKey=keys.get(1).getAsBoolean();Settings.hasSapphireKey=keys.get(2).getAsBoolean();
            player.currentHealth=stats.get(0).getAsInt();player.maxHealth=stats.get(1).getAsInt();player.gold=stats.get(2).getAsInt();
            player.masterDeck.clear();
            for(JsonElement el:config.getAsJsonArray("deck")){
                JsonArray face=el.getAsJsonArray();
                player.masterDeck.group.add(CardLibrary.getCopy(face.get(0).getAsString(),face.get(1).getAsInt(),0));
            }
            player.relics.clear();
            for(JsonElement value:config.getAsJsonArray("held")){
                JsonArray row=value.getAsJsonArray();
                AbstractRelic r=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+row.get(0).getAsString()).newInstance();
                player.relics.add(r);r.setCounter(row.get(1).getAsInt()-1);
            }
            JsonArray belt=config.getAsJsonArray("belt");player.potionSlots=belt.size();player.potions.clear();
            for(int i=0;i<belt.size();i++){
                player.potions.add(new PotionSlot(i));
                if(!belt.get(i).isJsonNull())player.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));
            }
            AbstractDungeon.overlayMenu.proceedButton.hide();EventRoom event=new EventRoom();
            AbstractDungeon.getCurrMapNode().room=event;RoomEventDialog.optionList.clear();
            event.event=new MaskedBandits();event.event.onEnterRoom();
            AbstractDungeon.miscRng=rng(config.getAsJsonArray("event_misc"));
            return;
        }
        if(stage==1 && room.phase==AbstractRoom.RoomPhase.COMBAT && room.monsters!=null &&
               room.monsters.monsters.size()==3 && player.hand.size()>=5) {
            stage=2;

            player.hand.clear();player.hand.group.add(CardLibrary.getCopy("Dagger Spray"));
            String[] actors={"BanditChild","BanditLeader","BanditBear"};int slot=0;
            for(AbstractMonster m:room.monsters.monsters){
                if(!actors[slot++].equals(m.id))throw new IllegalStateException("Wrong event encounter "+m.id);
                m.currentHealth=1;m.currentBlock=0;m.healthBarUpdatedEvent();
            }
            player.hand.refreshHandLayout();player.hand.applyPowers();
            JsonObject cursors=config.getAsJsonObject("reward_rng");
            AbstractDungeon.cardRng=rng(cursors.getAsJsonArray("card"));
            AbstractDungeon.potionRng=rng(cursors.getAsJsonArray("potion"));
            field("cardBlizzRandomizer").setInt(null,cursors.get("rarity").getAsInt());
            AbstractRoom.blizzardPotionMod=cursors.get("potion_chance").getAsInt();
            return;
        }
        if(stage==2 && AbstractDungeon.screen==AbstractDungeon.CurrentScreen.COMBAT_REWARD) {
            record(room);stage=3;
        }
    }
}
