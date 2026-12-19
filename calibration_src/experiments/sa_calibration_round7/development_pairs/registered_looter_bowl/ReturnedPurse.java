package r7.bowlpurse;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.exordium.Looter;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.*;
import java.lang.reflect.Field;
import java.nio.file.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ReturnedPurse {
    static int phase;static Path root;static JsonObject plan;
    static Random stream(JsonArray a) {
        Random r=new Random(1L);
        r.random.setState(Long.parseUnsignedLong(a.get(0).getAsString()),Long.parseUnsignedLong(a.get(1).getAsString()));
        r.counter=a.get(2).getAsInt();return r;
    }
    static JsonArray words(Random r) {
        JsonArray a=new JsonArray();a.add(Long.toUnsignedString(r.random.getState(0)));a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);return a;
    }
    static Field field(Class<?> c,String n)throws Exception {Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
    public static void Postfix(AbstractDungeon dungeon)throws Exception {
        if(phase==3 || Settings.seed==null || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null){root=Paths.get(System.getProperty("r7.bowlpurse"));plan=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("start")),"UTF-8")).getAsJsonObject();}
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20 || Settings.seed!=Long.parseUnsignedLong(plan.get("seed").getAsString()))return;
        AbstractRoom room=AbstractDungeon.getCurrRoom();JsonArray stats=plan.getAsJsonArray("stats");
        if(phase==0 && room instanceof NeowRoom){
            phase=1;AbstractDungeon.floorNum=stats.get(3).getAsInt()-1;
            AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Looter");
            MapRoomNode node=new MapRoomNode(0,0);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        if(phase==1 && room.phase==AbstractRoom.RoomPhase.COMBAT && room.monsters!=null && p.hand.size()==7){
            Looter thief=(Looter)room.monsters.monsters.get(0);
            if(room.monsters.monsters.size()!=1 || thief.currentHealth<=0)throw new IllegalStateException("Expected one living Looter");
            phase=2;
            p.currentHealth=stats.get(0).getAsInt();p.maxHealth=stats.get(1).getAsInt();p.gold=stats.get(2).getAsInt();p.healthBarUpdatedEvent();
            p.masterDeck.clear();
            for(JsonElement value:plan.getAsJsonArray("deck")){
                JsonArray c=value.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));
            }
            p.relics.clear();
            for(JsonElement value:plan.getAsJsonArray("held")){
                JsonArray c=value.getAsJsonArray();AbstractRelic relic=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+c.get(0).getAsString()).newInstance();
                p.relics.add(relic);relic.setCounter(c.get(1).getAsInt()-1);
            }
            JsonArray belt=plan.getAsJsonArray("belt");p.potionSlots=belt.size();p.potions.clear();
            for(int i=0;i<belt.size();i++){p.potions.add(new PotionSlot(i));if(!belt.get(i).isJsonNull())p.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));}
            Settings.hasRubyKey=stats.get(12).getAsInt()!=0;Settings.hasEmeraldKey=stats.get(13).getAsInt()!=0;Settings.hasSapphireKey=stats.get(14).getAsInt()!=0;
            field(Looter.class,"stolenGold").setInt(thief,plan.get("purse").getAsInt());thief.currentHealth=1;thief.currentBlock=0;thief.healthBarUpdatedEvent();
            p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Strike_G"));p.hand.refreshHandLayout();p.hand.applyPowers();
            JsonObject r=plan.getAsJsonObject("streams");AbstractDungeon.treasureRng=stream(r.getAsJsonArray("treasure"));
            AbstractDungeon.potionRng=stream(r.getAsJsonArray("potion"));AbstractDungeon.cardRng=stream(r.getAsJsonArray("card"));
            field(AbstractDungeon.class,"cardBlizzRandomizer").setInt(null,r.get("rarity").getAsInt());
            AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();return;
        }
        if(phase==2 && AbstractDungeon.screen==AbstractDungeon.CurrentScreen.COMBAT_REWARD){
            JsonObject end=new JsonObject();end.add("treasure",words(AbstractDungeon.treasureRng));end.add("card",words(AbstractDungeon.cardRng));end.add("potion",words(AbstractDungeon.potionRng));
            end.addProperty("rarity",field(AbstractDungeon.class,"cardBlizzRandomizer").getInt(null));end.addProperty("potion_chance",AbstractRoom.blizzardPotionMod);
            JsonArray keys=new JsonArray();keys.add(Settings.hasRubyKey);keys.add(Settings.hasEmeraldKey);keys.add(Settings.hasSapphireKey);end.add("source_keys",keys);
            Files.write(root.resolve("generated"),end.toString().getBytes("UTF-8"));phase=3;
        }
    }
}
