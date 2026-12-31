import java.lang.reflect.*;
import java.util.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.tempCards.Shiv;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.localization.CardStrings;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.monsters.city.ShelledParasite;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.relics.*;
import com.megacrit.cardcrawl.rooms.*;
import sun.misc.Unsafe;

public class RetailCity {
    static class QuietPen extends PenNib { public void flash() {} }
    static class QuietHorn extends GremlinHorn { public void flash() {} }
    static void require(boolean ok) { if (!ok) throw new AssertionError("Unexpected original result"); }
    public static void main(String[] args) throws Exception {
        Field u=Unsafe.class.getDeclaredField("theUnsafe");
        u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        TheSilent player=RetailBox.shell(TheSilent.class);
        player.isPlayer=true;player.relics=new ArrayList<>();player.powers=new ArrayList<>();
        com.megacrit.cardcrawl.core.CardCrawlGame.sound=RetailBox.shell(RetailSpores.Mute.class);
        AbstractDungeon.player=player;AbstractDungeon.actionManager=RetailBox.shell(RetailSpores.Collector.class);
        Field current=AbstractDungeon.class.getDeclaredField("currMapNode");current.setAccessible(true);
        current.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractRoom room=RetailBox.shell(MonsterRoom.class);room.phase=AbstractRoom.RoomPhase.COMBAT;
        AbstractDungeon.getCurrMapNode().setRoom(room);
        FungiBeast mushroom=RetailBox.shell(FungiBeast.class);
        ShelledParasite parasite=RetailBox.shell(ShelledParasite.class);
        parasite.currentHealth=54;parasite.currentBlock=13;
        mushroom.currentHealth=0;mushroom.isDying=true;
        room.monsters=new MonsterGroup(new AbstractMonster[]{parasite,mushroom});
        RetailSpores.labels(SporeCloudPower.class);RetailSpores.labels(VulnerablePower.class);
        GainStrengthPower shackled=RetailBox.shell(GainStrengthPower.class);
        shackled.owner=mushroom;shackled.amount=6;
        SporeCloudPower spores=RetailBox.shell(SporeCloudPower.class);
        spores.owner=mushroom;spores.amount=2;
        mushroom.powers=new ArrayList<>(Arrays.asList(shackled,spores));
        List<AbstractGameAction> queue=RetailSpores.queue;
        for(AbstractPower p:mushroom.powers) p.onDeath();
        require(queue.size()==1&&queue.get(0).target==player&&RetailSpores.power(queue.get(0)) instanceof VulnerablePower&&
                RetailSpores.power(queue.get(0)).amount==2&&shackled.amount==6&&parasite.currentHealth==54&&parasite.currentBlock==13);
        System.out.println("SPORES\t6\t2\t54\t13");
        queue.clear();parasite.isDying=true;parasite.currentHealth=0;
        for(AbstractPower p:mushroom.powers) p.onDeath();
        require(queue.isEmpty());System.out.println("SPORES_LAST\t0");

        Cultist[] cultists=new Cultist[3];
        for(int i=0;i<3;i++){cultists[i]=RetailBox.shell(Cultist.class);cultists[i].currentHealth=new int[]{33,13,17}[i];}
        room.monsters=new MonsterGroup(cultists);
        CardStrings text=new CardStrings();text.NAME="Shiv";text.DESCRIPTION="Shiv";
        RetailBox.set(Shiv.class,"cardStrings",text);
        Shiv card=new Shiv();require(card.exhaust&&card.costForTurn==0&&card.baseDamage==4&&card.type==AbstractCard.CardType.ATTACK);
        WristBlade wrist=RetailBox.shell(WristBlade.class);
        StrengthPower strength=RetailBox.shell(StrengthPower.class);strength.amount=1;
        PenNibPower penPower=RetailBox.shell(PenNibPower.class);penPower.amount=1;penPower.owner=player;
        DamageInfo.DamageType type=DamageInfo.DamageType.NORMAL;
        card.damage=(int)penPower.atDamageGive(strength.atDamageGive(wrist.atDamageModify(card.baseDamage,card),type),type);
        card.use(player,cultists[2]);
        require(card.damage==18&&queue.size()==1&&queue.get(0) instanceof DamageAction&&queue.get(0).target==cultists[2]);
        QuietPen pen=RetailBox.shell(QuietPen.class);pen.counter=9;
        queue.clear();pen.onUseCard(card,null);penPower.onUseCard(card,null);
        require(pen.counter==0&&queue.size()==1&&queue.get(0) instanceof RemoveSpecificPowerAction&&queue.get(0).target==player);
        System.out.println("SHIV\t4\t18\t2\t0");
        card.costForTurn=1;require(wrist.atDamageModify(4,card)==4);
        require(penPower.atDamageGive(9,DamageInfo.DamageType.HP_LOSS)==9);
        System.out.println("EXCLUSIONS\t4\t9");
        queue.clear();QuietHorn horn=RetailBox.shell(QuietHorn.class);
        cultists[2].currentHealth=0;cultists[2].isDying=true;horn.onMonsterDeath(cultists[2]);
        Field amount=GainEnergyAction.class.getDeclaredField("energyGain");amount.setAccessible(true);
        require(queue.size()==3&&queue.get(1) instanceof GainEnergyAction&&amount.getInt(queue.get(1))==1&&
            queue.get(2) instanceof DrawCardAction&&queue.get(2).amount==1&&cultists[0].currentHealth==33&&cultists[1].currentHealth==13);
        System.out.println("HORN\t1\t1\t33\t13");
        ThornsPower thorns=RetailBox.shell(ThornsPower.class);thorns.owner=player;thorns.amount=3;
        cultists[0].currentHealth=33;cultists[1].currentHealth=4;
        Field data=DamageAction.class.getDeclaredField("info");data.setAccessible(true);
        for(int i=0;i<2;i++){
            queue.clear();int passed=thorns.onAttacked(new DamageInfo(cultists[i],0,DamageInfo.DamageType.NORMAL),0);
            require(passed==0&&queue.size()==1&&queue.get(0) instanceof DamageAction&&queue.get(0).target==cultists[i]);
            DamageInfo returned=(DamageInfo)data.get(queue.get(0));
            require(returned.output==3&&returned.owner==player&&returned.type==DamageInfo.DamageType.THORNS);
        }
        queue.clear();thorns.onAttacked(new DamageInfo(cultists[1],2,DamageInfo.DamageType.HP_LOSS),2);
        require(queue.isEmpty());System.out.println("THORNS\t0\t3\t3\t0");
    }
}
