package r7.timer;
import java.nio.file.*;
import java.util.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class RetailTimerRoom {
    static int phase;
    public static void Postfix(AbstractDungeon d) throws Exception {
        if(AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null) return;
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20) return;
        if(phase==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom) {
            phase=1;
            AbstractDungeon.floorNum=41;
            AbstractDungeon.monsterList.clear();
            AbstractDungeon.monsterList.add("3 Shapes");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        if(phase==1 && AbstractDungeon.getCurrRoom().phase==AbstractRoom.RoomPhase.COMBAT && p.hand.size()>=7) {
            phase=2;p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Vault"));
            p.hand.refreshHandLayout();p.hand.applyPowers();
        }
    }
}
