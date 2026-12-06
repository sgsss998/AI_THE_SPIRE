package r7.siblingthorns;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.rooms.*;
import java.nio.file.*;

/** Rebuild the pre-end-turn positions once. Retail subsequently owns all actions, targeting and spawn order. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class ThornsSplit {
    static int stage;
    static JsonObject plan;
    public static void Postfix(AbstractDungeon dungeon) throws Exception {
        if(stage==2||Settings.seed==null||AbstractDungeon.currMapNode==null||AbstractDungeon.getCurrRoom()==null)return;
        if(plan==null)plan=new JsonParser().parse(new String(Files.readAllBytes(Paths.get(System.getProperty("r7.thornsplit"),"plan")),"UTF-8")).getAsJsonObject();
        AbstractPlayer p=AbstractDungeon.player;
        if(p==null||p.chosenClass!=AbstractPlayer.PlayerClass.THE_SILENT||AbstractDungeon.ascensionLevel!=20||Settings.seed.longValue()!=plan.get("seed").getAsLong())return;
        if(stage==0&&AbstractDungeon.getCurrRoom() instanceof NeowRoom){
            stage=1;AbstractDungeon.floorNum=15;AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("Small Slimes");
            MapRoomNode node=new MapRoomNode(3,14);node.room=new MonsterRoom();
            AbstractDungeon.closeCurrentScreen();AbstractDungeon.previousScreen=AbstractDungeon.CurrentScreen.NONE;
            AbstractDungeon.screen=AbstractDungeon.CurrentScreen.NONE;AbstractDungeon.isScreenUp=false;
            AbstractDungeon.nextRoom=node;CardCrawlGame.dungeon.nextRoomTransition();return;
        }
        AbstractRoom room=AbstractDungeon.getCurrRoom();
        if(stage!=1||room.phase!=AbstractRoom.RoomPhase.COMBAT||room.monsters==null||p.hand.size()<7)return;
        stage=2;boolean spike=plan.get("index").getAsInt()==566;int thorns=plan.get("thorns").getAsInt();
        room.monsters.monsters.clear();AbstractMonster s=new SpikeSlime_L(-385,0),a=new AcidSlime_L(120,0),boss=new SlimeBoss();
        room.monsters.monsters.add(s);room.monsters.monsters.add(boss);room.monsters.monsters.add(a);room.monsters.init();
        boss.isDead=true;boss.isDying=true;boss.currentHealth=0;boss.maxHealth=150;boss.hideHealthBar();
        p.currentHealth=spike?32:36;p.maxHealth=spike?66:60;p.currentBlock=spike?6:0;p.healthBarUpdatedEvent();p.powers.clear();
        p.powers.add(new FrailPower(p,spike?2:3,false));
        if(thorns>0)p.powers.add(new ThornsPower(p,thorns));
        if(!spike)p.powers.add(new DexterityPower(p,3));
        s.maxHealth=a.maxHealth=spike?59:58;s.currentHealth=spike?22:46;a.currentHealth=spike?56:11;
        a.currentBlock=s.currentBlock=0;a.powers.clear();s.powers.clear();
        if(!spike){s.powers.add(new WeakPower(s,2,false));a.powers.add(new WeakPower(a,1,false));}
        AbstractMonster splitting=spike?s:a, attacking=spike?a:s;
        splitting.setMove((byte)3,AbstractMonster.Intent.UNKNOWN);
        attacking.setMove((byte)(spike?2:1),spike?AbstractMonster.Intent.ATTACK:AbstractMonster.Intent.ATTACK_DEBUFF,attacking.damage.get(spike?1:0).base);
        for(AbstractMonster m:new AbstractMonster[]{a,s}){m.applyPowers();m.createIntent();m.healthBarUpdatedEvent();}
        p.hand.clear();p.hand.group.add(CardLibrary.getCopy("Slimed"));if(spike)p.hand.group.add(CardLibrary.getCopy("Defend_G"));
        p.hand.refreshHandLayout();p.hand.applyPowers();
        // Diagnostic target probe on the following turn. No effect on the original split, retaliation or attack.
        p.drawPile.clear();for(int i=0;i<12;i++)p.drawPile.addToTop(CardLibrary.getCopy("Strike_G"));
    }
}
