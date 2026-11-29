package r7.awakened;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.monsters.AbstractMonster;

/** New physical objects recreate the archived hand/discard faces, belt positions, and first enemy HP.
 * Once that decision is reached all subsequent command handling and effects are unmodified retail. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class FixtureAwakened {
    static int stage;
    public static void Postfix(AbstractDungeon dungeon) {
        if(stage==2 || Settings.seed==null || Settings.seed.longValue()!=35L || AbstractDungeon.currMapNode==null
           || AbstractDungeon.getCurrRoom()==null)return;
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom) {
            stage=1;
            AbstractDungeon.floorNum=0;
            AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("ENCOUNTER");
            MapRoomNode node=new MapRoomNode(3,0);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1 || room.phase!=AbstractRoom.RoomPhase.COMBAT || room.monsters==null || p.hand.size()<START_DRAW)return;
        stage=2;
        p.hand.clear();p.discardPile.clear();
        for(String id:new String[]{HAND_FACES})p.hand.group.add(CardLibrary.getCopy(id));
        for(String id:new String[]{DISCARD_FACES})p.discardPile.group.add(CardLibrary.getCopy(id));
        p.hand.refreshHandLayout();p.hand.applyPowers();
        p.obtainPotion(MEMORY_SLOT,new LiquidMemories());
        p.obtainPotion(OTHER_SLOT,new OTHER_POTION());
        AbstractMonster first=room.monsters.monsters.get(0);FIRST_MAX first.currentHealth=START_HP;first.healthBarUpdatedEvent();
    }
}
