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

/** Set the initial cards, two potions and an ordinary encounter. All subsequent moves are the actual original game. */
@SpirePatch(clz=NeowRoom.class,method="update")
public final class FixtureAwakened {
    static boolean used;
    public static void Postfix(NeowRoom room) {
        if(used || Settings.seed==null || Settings.seed.longValue()!=35L)return;
        used=true;
        AbstractPlayer p=AbstractDungeon.player;
        if(p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)
            throw new IllegalStateException("Expected Silent A20");
        p.masterDeck.clear();
        for(int i=0;i<12;i++)p.masterDeck.addToBottom(CardLibrary.getCopy("Defend_G"));
        p.obtainPotion(0,new com.megacrit.cardcrawl.potions.LiquidMemories());
        p.obtainPotion(1,new com.megacrit.cardcrawl.potions.ExplosivePotion());
        AbstractDungeon.floorNum=0;AbstractDungeon.actNum=1;
        AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Cultist");
        MapRoomNode node=new MapRoomNode(3,0);node.room=new MonsterRoom();
        AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
        AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
        AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();
    }
}
