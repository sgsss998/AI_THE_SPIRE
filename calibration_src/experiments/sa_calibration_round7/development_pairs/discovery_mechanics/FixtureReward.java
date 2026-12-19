package r7.witness;
import java.util.*;
import java.nio.file.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.rewards.RewardItem;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.*;
/** Install only the starting encounter. All reward decisions then go through the original game. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class FixtureReward {
    static boolean placed;
    public static void Postfix(NeowRoom n) throws Exception {
        String path=System.getProperty("spire.r7.bowl"); if(placed||path==null)return;
        if(Settings.seed==null||Settings.seed.longValue()!=3826693790723176702L)throw new IllegalStateException("wrong seed");
        placed=true;
        List<String> config=Files.readAllLines(Paths.get(path));
        AbstractPlayer p=AbstractDungeon.player;
        p.masterDeck.group.clear();
        for(String line:config){String[] pair=line.split("~");p.masterDeck.group.add(CardLibrary.getCopy(pair[0],Integer.parseInt(pair[1]),0));}
        AbstractDungeon.floorNum=11;p.currentHealth=1;p.maxHealth=72;p.gold=272;
        p.relics.clear();p.relics.add(new SnakeRing());p.relics.add(new Orichalcum());
        AbstractDungeon.getCurrMapNode().hasEmeraldKey=true;
        MonsterRoomElite room=new MonsterRoomElite();AbstractDungeon.getCurrMapNode().room=room;
        room.phase=AbstractRoom.RoomPhase.COMPLETE;room.isBattleOver=true;room.rewardTime=true;
        RewardItem item=new RewardItem(new SingingBowl());
        room.rewards.add(item);
        room.rewards.add(new RewardItem(item,RewardItem.RewardType.EMERALD_KEY));
        AbstractDungeon.combatRewardScreen.open();
        for(RewardItem r:AbstractDungeon.combatRewardScreen.rewards)if(r.type==RewardItem.RewardType.CARD){
            r.cards.clear();for(String name:new String[]{"Storm of Steel","Skewer","Choke"})r.cards.add(CardLibrary.getCopy(name));}
    }
}
