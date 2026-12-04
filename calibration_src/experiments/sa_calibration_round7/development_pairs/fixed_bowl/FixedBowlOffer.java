package r7.witness;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import java.nio.file.*;

@SpirePatch(clz=NeowRoom.class, method="update")
public class FixedBowlOffer {
    static boolean installed;
    static AbstractCard card(JsonElement e) {
        JsonArray pair=e.getAsJsonArray();
        return CardLibrary.getCopy(pair.get(0).getAsString(),pair.get(1).getAsInt(),0);
    }
    public static void Postfix(NeowRoom neow) throws Exception {
        String file=System.getProperty("spire.r7.bowl");
        if(installed || file==null) return;
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(file)),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null || Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString())) throw new IllegalStateException("seed mismatch");
        installed=true;
        AbstractPlayer player=AbstractDungeon.player;
        JsonArray stats=cfg.getAsJsonArray("stats");
        player.currentHealth=stats.get(0).getAsInt(); player.maxHealth=stats.get(1).getAsInt(); player.gold=stats.get(2).getAsInt();
        AbstractDungeon.floorNum=stats.get(3).getAsInt();
        player.masterDeck.group.clear();
        for(JsonElement e:cfg.getAsJsonArray("deck")) player.masterDeck.group.add(card(e));
        player.relics.clear();
        for(JsonElement e:cfg.getAsJsonArray("held")) {
            JsonArray pair=e.getAsJsonArray();
            AbstractRelic relic=(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+pair.get(0).getAsString()).newInstance();
            relic.counter=pair.get(1).getAsInt()-1;
            player.relics.add(relic);
        }
        JsonArray belt=cfg.getAsJsonArray("belt");
        for(int i=0;i<belt.size();i++) if(!belt.get(i).isJsonNull()) player.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));
        JsonArray keys=cfg.getAsJsonArray("keys");
        Settings.hasRubyKey=keys.get(0).getAsInt()!=0; Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0; Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        MonsterRoom room=new MonsterRoom();
        AbstractDungeon.getCurrMapNode().room=room;
        room.phase=AbstractRoom.RoomPhase.COMPLETE; room.isBattleOver=true; room.rewardTime=true;
        if(!cfg.get("gold").isJsonNull()) room.rewards.add(new RewardItem(cfg.get("gold").getAsInt()));
        AbstractDungeon.combatRewardScreen.open();
        for(RewardItem reward:AbstractDungeon.combatRewardScreen.rewards) if(reward.type==RewardItem.RewardType.CARD) {
            reward.cards.clear();
            for(JsonElement e:cfg.getAsJsonArray("cards")) reward.cards.add(card(e));
        }
    }
}
