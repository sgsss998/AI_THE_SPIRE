import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.actions.unique.PoisonLoseHpAction;
import com.megacrit.cardcrawl.actions.unique.GainEnergyIfDiscardAction;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.cards.green.SneakyStrike;
import com.megacrit.cardcrawl.cards.green.DaggerSpray;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.localization.PowerStrings;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.city.Mugger;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.rooms.*;
import java.lang.reflect.*;
import java.util.*;
import sun.misc.Unsafe;

public class RetailCombatRules {
    static final List<AbstractGameAction> queue=new ArrayList<>();
    public static class Capture extends GameActionManager {
        public void addToTop(AbstractGameAction a){queue.add(0,a);}
        public void addToBottom(AbstractGameAction a){queue.add(a);}
    }
    static <T extends AbstractMonster> T actor(Class<T> type,int hp) throws Exception {
        T m=RetailBox.shell(type);m.currentHealth=m.maxHealth=hp;m.powers=new ArrayList<>();return m;
    }
    static void need(boolean flag){if(!flag)throw new AssertionError("different original branch");}
    public static void main(String[] args) throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        PowerStrings labels=new PowerStrings();labels.DESCRIPTIONS=new String[]{"a","b","c","d","e"};
        RetailBox.set(StrengthPower.class,"powerStrings",labels);RetailBox.set(StrengthPower.class,"DESCRIPTIONS",labels.DESCRIPTIONS);
        RetailBox.set(PoisonPower.class,"powerStrings",labels);RetailBox.set(PoisonPower.class,"DESCRIPTIONS",labels.DESCRIPTIONS);
        TheSilent p=RetailBox.shell(TheSilent.class);p.relics=new ArrayList<>();p.powers=new ArrayList<>();p.isPlayer=true;
        AbstractDungeon.player=p;AbstractDungeon.actionManager=RetailBox.shell(Capture.class);
        Field field=AbstractDungeon.class.getDeclaredField("currMapNode");field.setAccessible(true);
        field.set(null,RetailBox.shell(MapRoomNode.class));AbstractRoom room=RetailBox.shell(MonsterRoom.class);
        AbstractDungeon.getCurrMapNode().setRoom(room);room.phase=AbstractRoom.RoomPhase.COMBAT;
        for(int maximum:new int[]{37,49})for(int stacks:new int[]{1,2}){
            Looter looter=actor(Looter.class,maximum);Mugger mugger=actor(Mugger.class,54);
            room.monsters=new MonsterGroup(new AbstractMonster[]{looter,mugger});
            SneakyStrike strike=RetailBox.shell(SneakyStrike.class);strike.damage=12;strike.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
            GameActionManager.totalDiscardedThisTurn=0;queue.clear();strike.use(p,looter);
            need(queue.size()==2&&queue.get(0) instanceof DamageAction&&queue.get(0).target==looter&&queue.get(1) instanceof GainEnergyIfDiscardAction);
            queue.get(1).update();need(queue.get(1).isDone);
            CorpseExplosionPower blast=RetailBox.shell(CorpseExplosionPower.class);blast.amount=stacks;blast.owner=looter;
            looter.currentHealth=0;looter.isDying=true;queue.clear();blast.onDeath();
            need(queue.size()==1&&queue.get(0) instanceof DamageAllEnemiesAction);
            DamageAllEnemiesAction all=(DamageAllEnemiesAction)queue.get(0);
            need(all.damage.length==2&&all.damage[1]==maximum*stacks&&all.damageType==DamageInfo.DamageType.THORNS);
            System.out.println("BLAST\t"+maximum+"\t"+stacks+"\t"+all.damage[1]);
        }
        GremlinWarrior mad=actor(GremlinWarrior.class,9);GremlinFat fat=actor(GremlinFat.class,14);
        room.monsters=new MonsterGroup(new AbstractMonster[]{mad,fat});
        AngryPower angry=RetailBox.shell(AngryPower.class);angry.owner=mad;angry.amount=2;
        for(DamageInfo.DamageType type:DamageInfo.DamageType.values()){
            queue.clear();int damage=angry.onAttacked(new DamageInfo(p,6,type),6);
            need(damage==6);
            int expected=type==DamageInfo.DamageType.NORMAL?1:0;
            need(queue.size()==expected);
            if(expected==1){
                ApplyPowerAction change=(ApplyPowerAction)queue.get(0);need(change.target==mad&&change.amount==2);
                mad.isDying=true;change.update();need(change.isDone&&mad.powers.isEmpty());mad.isDying=false;
            }
            System.out.println("ANGER\t"+type.name()+"\t"+expected);
        }
        PoisonPower toxin=RetailBox.shell(PoisonPower.class);toxin.owner=mad;toxin.amount=10;
        queue.clear();toxin.atStartOfTurn();
        need(queue.size()==1&&queue.get(0) instanceof PoisonLoseHpAction&&queue.get(0).target==mad&&queue.get(0).amount==10);
        System.out.println("POISON\t"+queue.get(0).amount+"\t"+mad.currentHealth);
        GremlinTsundere shield=actor(GremlinTsundere.class,2);GremlinThief dead=actor(GremlinThief.class,14);
        mad.currentHealth=dead.currentHealth=0;mad.isDying=true;dead.isDead=dead.isDying=true;
        room.monsters=new MonsterGroup(new AbstractMonster[]{mad,dead,shield,fat});
        NoxiousFumesPower fumes=RetailBox.shell(NoxiousFumesPower.class);fumes.owner=p;fumes.amount=3;
        queue.clear();fumes.atStartOfTurnPostDraw();
        need(queue.size()==2&&queue.get(0).target==shield&&queue.get(1).target==fat&&queue.get(0).amount==3&&queue.get(1).amount==3);
        System.out.println("FUMES\t2\t3\t3");
        DaggerSpray spray=RetailBox.shell(DaggerSpray.class);
        AbstractDungeon.lastCombatMetricKey="Gremlin Gang";
        spray.multiDamage=new int[]{6,6,6,6};spray.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
        queue.clear();spray.use(p,null);
        int hits=0;
        for(AbstractGameAction action:queue)if(action instanceof DamageAllEnemiesAction){
            DamageAllEnemiesAction strike=(DamageAllEnemiesAction)action;
            need(Arrays.equals(strike.damage,spray.multiDamage)&&strike.damageType==DamageInfo.DamageType.NORMAL);hits++;
        }
        need(hits==2);
        System.out.println("SPRAY\t"+hits+"\t"+spray.multiDamage.length+"\t"+spray.multiDamage[0]);
    }
}
