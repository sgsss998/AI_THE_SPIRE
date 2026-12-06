package r7.witness;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.relics.SingingBowl;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

@SpirePatch(clz=NeowRoom.class,method="update")
public class Fixture {
    static Path dir;
    static String flags="";
    @SpirePatch(clz=CardCrawlGame.class,method="update")
    public static class Keys {
        public static void Postfix() throws Exception {
            if (dir==null) return;
            String value="["+Settings.hasRubyKey+","+Settings.hasEmeraldKey+","+Settings.hasSapphireKey+"]";
            if (value.equals(flags)) return;
            Path out=dir.resolve("keys.tmp");
            Files.write(out,value.getBytes("UTF-8"));
            Files.move(out,dir.resolve("keys"),StandardCopyOption.REPLACE_EXISTING);
            flags=value;
        }
    }
    public static void Postfix(NeowRoom n) throws Exception {
        String path=System.getProperty("r7.elite.bowl");
        if (dir!=null||path==null) return;
        dir=Paths.get(path);
        JsonObject cfg=new JsonParser().parse(new String(Files.readAllBytes(dir.resolve("start")),"UTF-8")).getAsJsonObject();
        if (!Settings.seed.equals(cfg.get("seed").getAsLong())) throw new IllegalStateException("seed mismatch");
        JsonArray stats=cfg.getAsJsonArray("stats"); AbstractPlayer p=AbstractDungeon.player;
        AbstractDungeon.floorNum=stats.get(3).getAsInt(); p.currentHealth=stats.get(0).getAsInt();
        p.maxHealth=stats.get(1).getAsInt(); p.gold=stats.get(2).getAsInt();
        p.masterDeck.group.clear();
        for (JsonElement item:cfg.getAsJsonArray("deck")) {
            JsonArray pair=item.getAsJsonArray();
            p.masterDeck.group.add(CardLibrary.getCopy(pair.get(0).getAsString(),pair.get(1).getAsInt(),0));
        }
        p.relics.clear();
        for (JsonElement item:cfg.getAsJsonArray("relics")) {
            JsonArray pair=item.getAsJsonArray();String name=pair.get(0).getAsString();
            AbstractRelic relic=RelicLibrary.getRelic(name).makeCopy();
            if (!relic.relicId.equals(name)) throw new IllegalStateException(name);
            relic.instantObtain(p,p.relics.size(),false);relic.counter=pair.get(1).getAsInt();
        }
        p.potions.clear();p.potionSlots=stats.get(16).getAsInt();
        for (int i=0;i<p.potionSlots;i++) p.potions.add(new PotionSlot(i));
        Settings.hasRubyKey=false;Settings.hasEmeraldKey=false;Settings.hasSapphireKey=false;
        AbstractDungeon.getCurrMapNode().hasEmeraldKey=true;
        MonsterRoomElite room=new MonsterRoomElite();AbstractDungeon.getCurrMapNode().room=room;
        room.phase=AbstractRoom.RoomPhase.COMPLETE;room.isBattleOver=true;room.rewardTime=true;
        room.rewards.add(new RewardItem(cfg.get("gold_reward").getAsInt()));
        RewardItem bowl=new RewardItem(new SingingBowl());room.rewards.add(bowl);
        room.rewards.add(new RewardItem(bowl,RewardItem.RewardType.EMERALD_KEY));
        room.rewards.add(new RewardItem(PotionHelper.getPotion(cfg.get("potion").getAsString())));
        AbstractDungeon.combatRewardScreen.open();
        for (RewardItem r:AbstractDungeon.combatRewardScreen.rewards) if (r.type==RewardItem.RewardType.CARD) {
            r.cards.clear();
            for (JsonElement el:cfg.getAsJsonArray("cards")) {
                JsonArray pair=el.getAsJsonArray();
                r.cards.add(CardLibrary.getCopy(pair.get(0).getAsString(),pair.get(1).getAsInt(),0));
            }
        }
        Keys.Postfix();
    }
}
