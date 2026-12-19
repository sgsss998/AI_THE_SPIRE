import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.audio.SoundMaster;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.localization.PowerStrings;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.ShelledParasite;
import com.megacrit.cardcrawl.monsters.exordium.FungiBeast;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.rooms.*;
import java.util.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class RetailSpores {
    static List<AbstractGameAction> queue=new ArrayList<>();
    public static class Collector extends GameActionManager{
        public void addToBottom(AbstractGameAction a){queue.add(a);}
        public void addToTop(AbstractGameAction a){queue.add(0,a);}
    }
    public static class Mute extends SoundMaster{public long play(String key){return 0;}}
    static AbstractPower power(AbstractGameAction a)throws Exception{
        Field f=ApplyPowerAction.class.getDeclaredField("powerToApply");f.setAccessible(true);return (AbstractPower)f.get(a);
    }
    static void labels(Class<?> c)throws Exception{
        PowerStrings labels=new PowerStrings();labels.DESCRIPTIONS=new String[]{"a","b","c","d","e"};
        RetailBox.set(c,"powerStrings",labels);RetailBox.set(c,"DESCRIPTIONS",labels.DESCRIPTIONS);
    }
    public static void main(String[] args)throws Exception{
        Field unsafe=Unsafe.class.getDeclaredField("theUnsafe");unsafe.setAccessible(true);RetailBox.memory=(Unsafe)unsafe.get(null);
        labels(PlatedArmorPower.class);labels(SporeCloudPower.class);labels(VulnerablePower.class);
        TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();p.isPlayer=true;p.powers=new ArrayList<>();
        AbstractDungeon.player=p;AbstractDungeon.actionManager=RetailBox.shell(Collector.class);
        CardCrawlGame.sound=RetailBox.shell(Mute.class);
        Field f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);
        f.set(null,RetailBox.shell(MapRoomNode.class));AbstractRoom room=RetailBox.shell(MonsterRoom.class);
        AbstractDungeon.getCurrMapNode().setRoom(room);room.phase=AbstractRoom.RoomPhase.COMBAT;
        ShelledParasite parasite=RetailBox.shell(ShelledParasite.class);FungiBeast mushroom=RetailBox.shell(FungiBeast.class);
        room.monsters=new MonsterGroup(new AbstractMonster[]{parasite,mushroom});
        parasite.powers=new ArrayList<>();mushroom.powers=new ArrayList<>();
        parasite.currentHealth=parasite.maxHealth=70;mushroom.currentHealth=mushroom.maxHealth=25;
        parasite.usePreBattleAction();
        if(queue.size()!=2||!(power(queue.get(0)) instanceof PlatedArmorPower)||power(queue.get(0)).amount!=14
            ||!(queue.get(1) instanceof GainBlockAction)||queue.get(1).amount!=14)throw new AssertionError("parasite setup");
        queue.clear();mushroom.usePreBattleAction();AbstractPower spore=power(queue.get(0));
        if(!(spore instanceof SporeCloudPower)||spore.amount!=2||spore.owner!=mushroom)throw new AssertionError("fungal setup");
        mushroom.isDying=true;mushroom.currentHealth=0;queue.clear();spore.onDeath();
        if(queue.size()!=1||queue.get(0).target!=p)throw new AssertionError("target");
        AbstractPower vuln=power(queue.get(0));
        if(!(vuln instanceof VulnerablePower)||vuln.amount!=2||vuln.owner!=p)throw new AssertionError("spore amount");
        float scaled=vuln.atDamageReceive(21,DamageInfo.DamageType.NORMAL);if((int)scaled!=31)throw new AssertionError("damage");
        parasite.isDying=true;queue.clear();spore.onDeath();if(!queue.isEmpty())throw new AssertionError("end of battle");
        System.out.println("CHECK\t14\t14\t2\t21\t31\t0");
    }
}
