package r7.witness;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.shrines.GremlinWheelGame;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.helpers.PotionHelper;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.rewards.chests.SmallChest;
import java.nio.file.*;
import java.util.ArrayList;
import com.megacrit.cardcrawl.random.Random;

/** Stage only the initial contents. Every pickup and the linked key use the game's reward handlers. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class RelicOffer {
    static Path config;
    static String previousKeys;
    static AbstractRelic relic(String cls) throws Exception {
        return (AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+cls).newInstance();
    }
    static Random random(JsonArray state) {
        Random r=new Random(1L);
        r.random.setState(Long.parseUnsignedLong(state.get(0).getAsString()),Long.parseUnsignedLong(state.get(1).getAsString()));
        r.counter=state.get(2).getAsInt();return r;
    }
    static ArrayList<String> pool(JsonObject saved,String tier) {
        ArrayList<String> ids=new ArrayList<>();
        for(JsonElement item:saved.getAsJsonArray(tier))ids.add(item.getAsString());
        return ids;
    }
    public static void Postfix(NeowRoom first) throws Exception {
        String file=System.getProperty("spire.r7.relicOffer");
        if(config!=null || file==null)return;
        config=Paths.get(file);
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(config),"UTF-8")).getAsJsonObject();
        if(Settings.seed==null || Settings.seed.longValue()!=Long.parseUnsignedLong(cfg.get("seed").getAsString()))
            throw new IllegalStateException("wrong source seed");
        AbstractPlayer player=AbstractDungeon.player;
        JsonArray stats=cfg.getAsJsonArray("stats"),keys=cfg.getAsJsonArray("keys"),belt=cfg.getAsJsonArray("belt");
        player.currentHealth=stats.get(0).getAsInt();player.maxHealth=stats.get(1).getAsInt();
        player.gold=stats.get(2).getAsInt();AbstractDungeon.floorNum=stats.get(3).getAsInt();AbstractDungeon.actNum=stats.get(4).getAsInt();
        Settings.hasRubyKey=keys.get(0).getAsInt()!=0;Settings.hasEmeraldKey=keys.get(1).getAsInt()!=0;
        Settings.hasSapphireKey=keys.get(2).getAsInt()!=0;
        player.masterDeck.group.clear();
        for(JsonElement entry:cfg.getAsJsonArray("deck")) {
            JsonArray c=entry.getAsJsonArray();
            player.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));
        }
        player.relics.clear();
        for(JsonElement entry:cfg.getAsJsonArray("held")) {
            JsonArray r=entry.getAsJsonArray();
            AbstractRelic held=relic(r.get(0).getAsString());
            held.counter=r.get(1).getAsInt()-1;
            player.relics.add(held);
        }
        for(int i=0;i<belt.size();i++)if(!belt.get(i).isJsonNull())
            player.obtainPotion(i,PotionHelper.getPotion(belt.get(i).getAsString()));
        boolean chest=cfg.get("chest").getAsBoolean();
        AbstractRoom room;
        if(chest) {
            TreasureRoom treasure=new TreasureRoom();
            treasure.chest=new SmallChest();treasure.chest.isOpen=true;room=treasure;
        } else {
            JsonObject pools=cfg.getAsJsonObject("pools");
            AbstractDungeon.commonRelicPool=pool(pools,"common");AbstractDungeon.uncommonRelicPool=pool(pools,"uncommon");
            AbstractDungeon.rareRelicPool=pool(pools,"rare");
            AbstractDungeon.miscRng=random(cfg.getAsJsonArray("misc"));AbstractDungeon.relicRng=random(cfg.getAsJsonArray("relic"));
            room=new EventRoom();AbstractDungeon.getCurrMapNode().room=room;
            AbstractDungeon.overlayMenu.proceedButton.hide();
            room.event=new GremlinWheelGame();room.event.onEnterRoom();
            Keys.Postfix();return;
        }
        AbstractDungeon.getCurrMapNode().room=room;room.phase=AbstractRoom.RoomPhase.COMPLETE;
        room.rewardTime=true;room.isBattleOver=true;
        RewardItem lastRelic=null;
        for(JsonElement entry:cfg.getAsJsonArray("offers")) {
            JsonArray row=entry.getAsJsonArray();
            switch(row.get(0).getAsString()) {
            case "RELIC":lastRelic=new RewardItem(relic(row.get(1).getAsString()));room.rewards.add(lastRelic);break;
            case "KEY":if(lastRelic==null)throw new IllegalStateException("unlinked sapphire key");
                room.rewards.add(new RewardItem(lastRelic,RewardItem.RewardType.SAPPHIRE_KEY));break;
            case "GOLD":room.rewards.add(new RewardItem(row.get(1).getAsInt()));break;
            default:throw new IllegalStateException("unknown offer type");
            }
        }
        AbstractDungeon.combatRewardScreen.open();
        Keys.Postfix();
    }
    @SpirePatch(clz=CardCrawlGame.class,method="update")
    public static class Keys {
        public static void Postfix() throws Exception {
            if(config==null)return;
            String value="["+Settings.hasRubyKey+","+Settings.hasEmeraldKey+","+Settings.hasSapphireKey+"]";
            if(value.equals(previousKeys))return;
            Path temp=config.resolveSibling("keys.tmp");
            Files.write(temp,value.getBytes("UTF-8"));
            Files.move(temp,config.resolveSibling("keys"),StandardCopyOption.REPLACE_EXISTING);
            previousKeys=value;
        }
    }
}
