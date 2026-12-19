package r7.awakened;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoomBoss;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.Hexaghost;
import com.megacrit.cardcrawl.powers.StrengthPower;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.actions.GameActionManager;
import java.lang.reflect.Field;
import java.nio.file.*;

/** Recreate one source decision. Once offered, both death and next turn execute in the signed game. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public final class FixtureAwakened {
    static int stage;
    static String last="";
    static Field access(String name)throws Exception {Field f=Hexaghost.class.getDeclaredField(name);f.setAccessible(true);return f;}
    public static void Postfix(AbstractDungeon dungeon)throws Exception {
        if(Settings.seed==null || Settings.seed.longValue()!=35L || AbstractDungeon.currMapNode==null || AbstractDungeon.getCurrRoom()==null)return;
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null || p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT || AbstractDungeon.ascensionLevel!=20)return;
        if(stage==0 && AbstractDungeon.getCurrRoom() instanceof NeowRoom) {
            stage=1;AbstractDungeon.floorNum=15;AbstractDungeon.bossKey="Hexaghost";AbstractDungeon.bossList.clear();AbstractDungeon.bossList.add("Hexaghost");
            MapRoomNode node=new MapRoomNode(3,15);node.room=new MonsterRoomBoss();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(room.monsters==null || room.monsters.monsters.size()!=1 || !(room.monsters.monsters.get(0) instanceof Hexaghost))return;
        Hexaghost boss=(Hexaghost)room.monsters.monsters.get(0);
        if(stage==1 && room.phase==AbstractRoom.RoomPhase.COMBAT && p.hand.size()>=7) {
            p.currentHealth=STARTING_HP;p.maxHealth=66;p.currentBlock=10;p.healthBarUpdatedEvent();
            p.hand.clear();
            AbstractCard burn=CardLibrary.getCopy("Burn");burn.upgrade();p.hand.group.add(burn);p.hand.group.add(CardLibrary.getCopy("Strike_G"));
            p.hand.refreshHandLayout();p.hand.applyPowers();
            boss.currentHealth=154;boss.maxHealth=264;boss.healthBarUpdatedEvent();
            boss.powers.clear();boss.powers.add(new StrengthPower(boss,6));
            access("activated").setBoolean(boss,true);access("orbActiveCount").setInt(boss,5);access("burnUpgraded").setBoolean(boss,true);
            boss.moveHistory.clear();boss.moveHistory.add((byte)3);boss.moveHistory.add((byte)2);
            boss.setMove((byte)4,AbstractMonster.Intent.ATTACK_DEBUFF,boss.damage.get(1).base);boss.applyPowers();boss.createIntent();
            GameActionManager.turn=15;stage=2;
        }
        if(stage==2) {
            String v="["+p.currentHealth+","+p.currentBlock+","+GameActionManager.turn+","+boss.nextMove+","+access("orbActiveCount").getInt(boss)+","+AbstractDungeon.aiRng.counter+","+boss.moveHistory.toString()+"]";
            if(!v.equals(last)) {
                Path parent=Paths.get(System.getProperty("user.home")).getParent(),out=parent.resolve("hex-witness"),tmp=parent.resolve("hex.tmp");
                Files.write(tmp,v.getBytes("UTF-8"));Files.move(tmp,out,StandardCopyOption.REPLACE_EXISTING);last=v;
            }
        }
    }
}
