package r7.awakened;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoomBoss;

/** Assign only initial conditions. Every subsequent card, death, and rebirth runs in the game. */
@SpirePatch(clz=NeowRoom.class,method="update")
public final class FixtureAwakened {
    static boolean consumed;
    public static void Postfix(NeowRoom room) {
        if(consumed || Settings.seed==null || Settings.seed.longValue()!=35L)return;
        consumed=true;
        AbstractPlayer p=AbstractDungeon.player;
        if(p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)
            throw new IllegalStateException("Wrong initial character or ascension");
        AbstractDungeon.actNum=2;
        CardCrawlGame.dungeon=new com.megacrit.cardcrawl.dungeons.TheBeyond(p,new java.util.ArrayList<String>());
        p.obtainPotion(0,new com.megacrit.cardcrawl.potions.FairyPotion());
        p.maxHealth=66;p.currentHealth=66;p.gold=99;p.healthBarUpdatedEvent();
        p.masterDeck.clear();
        new com.megacrit.cardcrawl.relics.Lantern().instantObtain(p,p.relics.size(),true);
        for(int i=0;i<3;i++)p.masterDeck.addToBottom(CardLibrary.getCopy("RitualDagger",0,400));
        for(String id:new String[]{"Well Laid Plans","Defend_G","Defend_G","Strike_G"})
            p.masterDeck.addToBottom(CardLibrary.getCopy(id,0,0));
        AbstractDungeon.floorNum=49;AbstractDungeon.actNum=3;AbstractDungeon.bossKey="Awakened One";
        AbstractDungeon.bossList.clear();AbstractDungeon.bossList.add("Awakened One");AbstractDungeon.bossList.add("Donu and Deca");AbstractDungeon.bossList.add("Time Eater");
        MapRoomNode node=new MapRoomNode(3,15);node.room=new MonsterRoomBoss();
        AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
        AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
        AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();
    }
}
