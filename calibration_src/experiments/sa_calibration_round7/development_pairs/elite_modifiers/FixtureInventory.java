package r7.witness;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.*;
/** Restore the retained physical assets and rewards, then leave all pickup, upgrade and card selection to the game. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class FixtureInventory {
    static boolean ready;
    static AbstractRelic relic(String cls) throws Exception {
        return (AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+cls).newInstance();
    }
    public static void Postfix(NeowRoom neow) throws Exception {
        String file=System.getProperty("spire.r7.inventory"); if(ready||file==null)return;
        JsonObject j=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(file)),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null||Settings.seed.longValue()!=Long.parseUnsignedLong(j.get("seed").getAsString()))throw new IllegalStateException("wrong seed");
        ready=true;AbstractPlayer p=AbstractDungeon.player;JsonArray v=j.getAsJsonArray("stats");
        p.currentHealth=v.get(0).getAsInt();p.maxHealth=v.get(1).getAsInt();p.gold=v.get(2).getAsInt();AbstractDungeon.floorNum=v.get(3).getAsInt();
        p.masterDeck.group.clear();
        for(JsonElement elem:j.getAsJsonArray("deck")){
            JsonArray t=elem.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(t.get(0).getAsString(),t.get(1).getAsInt(),0));}
        p.relics.clear();
        for(JsonElement el:j.getAsJsonArray("held")){
            JsonArray t=el.getAsJsonArray();AbstractRelic r=relic(t.get(0).getAsString());r.counter=t.get(1).getAsInt()-1;p.relics.add(r);}
        JsonArray belt=j.getAsJsonArray("belt");
        for(int i=0;i<belt.size();i++)if(!belt.get(i).isJsonNull())p.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));
        JsonArray keys=j.getAsJsonArray("keys");Settings.hasRubyKey=keys.get(0).getAsInt()!=0;Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0;Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        MonsterRoomElite room=new MonsterRoomElite();AbstractDungeon.getCurrMapNode().room=room;
        room.phase=AbstractRoom.RoomPhase.COMPLETE;room.isBattleOver=true;room.rewardTime=true;
        RewardItem item=new RewardItem(relic(j.get("drop").getAsString()));room.rewards.add(item);
        if(j.get("green").getAsBoolean())room.rewards.add(new RewardItem(item,RewardItem.RewardType.EMERALD_KEY));
        if(!j.get("potion").isJsonNull())room.rewards.add(new RewardItem(PotionHelper.getPotion(j.get("potion").getAsString())));
        AbstractDungeon.combatRewardScreen.open();
        for(RewardItem r:AbstractDungeon.combatRewardScreen.rewards)if(r.type==RewardItem.RewardType.CARD){
            r.cards.clear();for(JsonElement el:j.getAsJsonArray("cards")){
                JsonArray t=el.getAsJsonArray();r.cards.add(CardLibrary.getCopy(t.get(0).getAsString(),t.get(1).getAsInt(),0));}}
    }
}
