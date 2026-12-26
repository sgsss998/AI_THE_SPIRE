package r7.awakened;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.events.city.MaskedBandits;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.rooms.EventRoom;

/** Set up the retail event and shorten its fight. All menu choices and rewards execute in the game. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class FixtureAwakened {
    static int stage;
    public static void Postfix(AbstractDungeon ignored) {
        if(stage==2 || Settings.seed==null || Settings.seed.longValue()!=35L || AbstractDungeon.currMapNode==null)return;
        AbstractPlayer player=AbstractDungeon.player;
        if(player==null || player.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;
            AbstractDungeon.floorNum=20;AbstractDungeon.actNum=2;
            AbstractDungeon.overlayMenu.proceedButton.hide();
            EventRoom event=new EventRoom();
            AbstractDungeon.getCurrMapNode().room=event;
            com.megacrit.cardcrawl.events.RoomEventDialog.optionList.clear();
            event.event=new MaskedBandits();
            event.event.onEnterRoom();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1 || room.phase!=AbstractRoom.RoomPhase.COMBAT || room.monsters==null || room.monsters.monsters.size()!=3 || player.hand.size()<7)return;
        stage=2;
        player.hand.clear();
        player.hand.group.add(CardLibrary.getCopy("Dagger Spray"));
        player.hand.refreshHandLayout();player.hand.applyPowers();
        for(AbstractMonster foe:room.monsters.monsters){
            foe.currentHealth=1;foe.currentBlock=0;foe.healthBarUpdatedEvent();
        }
    }
}
