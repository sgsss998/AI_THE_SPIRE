package r7.awakened;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.dungeons.TheBeyond;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.JawWorm;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.relics.BronzeScales;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import java.util.ArrayList;

/** Set up a low-HP Jaw Worm about to Thrash next to two live companions. */
@SpirePatch(clz=AbstractDungeon.class, method="update")
public final class FixtureAwakened {
    private static int stage;
    public static void Postfix(AbstractDungeon dungeon) {
        if (stage == 2 || Settings.seed == null || Settings.seed.longValue() != 35L ||
                AbstractDungeon.currMapNode == null || AbstractDungeon.getCurrRoom() == null) return;
        AbstractPlayer p=AbstractDungeon.player;
        if (p == null || p.chosenClass != AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel != 20) return;
        if (stage == 0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom) {
            stage=1;
            AbstractDungeon.actNum=2;
            CardCrawlGame.dungeon=new TheBeyond(p,new ArrayList<String>());
            p.maxHealth=91; p.currentHealth=91; p.healthBarUpdatedEvent();
            new BronzeScales().instantObtain(p,p.relics.size(),true);
            p.obtainPotion(0,new com.megacrit.cardcrawl.potions.FairyPotion());
            AbstractDungeon.floorNum=43; AbstractDungeon.actNum=3;
            AbstractDungeon.monsterList.clear(); AbstractDungeon.monsterList.add("Jaw Worm Horde");
            MapRoomNode node=new MapRoomNode(3,9); node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen(); AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE; AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node; CardCrawlGame.dungeon.nextRoomTransition();
            return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if (stage == 1 && room.phase == AbstractRoom.RoomPhase.COMBAT && room.monsters != null &&
                room.monsters.monsters.size() == 3 && p.hand.size() >= 5 && p.hasPower("Thorns")) {
            AbstractMonster m=room.monsters.monsters.get(0);
            if (!(m instanceof JawWorm)) throw new IllegalStateException("Expected Jaw Worm Horde");
            m.currentHealth=2; m.currentBlock=0; m.healthBarUpdatedEvent();
            m.setMove((byte)3,AbstractMonster.Intent.ATTACK_DEFEND,m.damage.get(1).base); m.createIntent();
            stage=2;
        }
    }
}
