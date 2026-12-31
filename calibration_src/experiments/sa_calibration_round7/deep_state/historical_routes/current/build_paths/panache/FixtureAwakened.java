package r7.awakened;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.dungeons.TheBeyond;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import java.util.ArrayList;

/** Give the original Silent precisely one Panache and six zero-cost, non-damaging skills. */
@SpirePatch(clz=NeowRoom.class,method="update")
public final class FixtureAwakened {
    static boolean used;
    public static void Postfix(NeowRoom room) {
        if(used || Settings.seed==null || Settings.seed.longValue()!=35L)return;
        used=true;
        AbstractPlayer p=AbstractDungeon.player;
        if(p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)
            throw new IllegalStateException("Expected Silent A20");
        AbstractDungeon.actNum=2;
        CardCrawlGame.dungeon=new TheBeyond(p,new ArrayList<String>());
        p.masterDeck.clear();
        for(int i=0;i<6;i++)p.masterDeck.addToBottom(CardLibrary.getCopy("Deflect"));
        p.masterDeck.addToBottom(CardLibrary.getCopy("Panache"));
        AbstractDungeon.floorNum=43;AbstractDungeon.actNum=3;
        AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Jaw Worm Horde");
        MapRoomNode node=new MapRoomNode(3,9);node.room=new MonsterRoom();
        AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
        AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
        AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();
    }
}
