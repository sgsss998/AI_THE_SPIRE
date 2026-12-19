package r7.awakened;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.dungeons.TheCity;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.potions.FirePotion;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import java.util.ArrayList;

/** Use the retail encounter factory. Set only opening targets/hand before any tested combat command. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class FixtureAwakened {
    static int stage;
    public static void Postfix(AbstractDungeon dungeon){
        if(stage==2||Settings.seed==null||Settings.seed.longValue()!=35L||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.actNum=1;CardCrawlGame.dungeon=new TheCity(p,new ArrayList<String>());
            AbstractDungeon.floorNum=19;AbstractDungeon.actNum=2;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Masked Bandits");
            MapRoomNode node=new MapRoomNode(3,2);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1||room.phase!=AbstractRoom.RoomPhase.COMBAT||room.monsters==null||room.monsters.monsters.size()!=3||p.hand.size()<7)return;
        stage=2;p.hand.clear();
        for(int i=0;i<3;i++)p.hand.group.add(CardLibrary.getCopy("Strike_G"));
        p.hand.refreshHandLayout();p.hand.applyPowers();p.obtainPotion(0,new FirePotion());
        for(int i=0;i<3;i++){AbstractMonster m=room.monsters.monsters.get(i);m.currentHealth=i==VICTIM?4:30;m.currentBlock=0;m.healthBarUpdatedEvent();
            if(i==VICTIM){ /* SOURCE_POWERS */ }}
    }
}
