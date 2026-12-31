import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.Hitbox;
import com.megacrit.cardcrawl.localization.CardStrings;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.ending.*;
import com.megacrit.cardcrawl.powers.*;
import com.megacrit.cardcrawl.random.Random;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.stances.NeutralStance;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.lang.reflect.*;import java.util.*;import java.util.stream.*;
import sun.misc.Unsafe;

/** Runs original monster move choice, turn action generation, damage, shuffle and card legality in an isolated JVM. */
public class RetailFight {
    static final String P="com.megacrit.cardcrawl.";
    static TheSilent p;static AbstractMonster[] enemies;
    static boolean heart;static int turn;
    static int actionsRun;static String policy;
    static final Map<String,String> classes=new LinkedHashMap<>();
    static {
        for(String pair:new String[]{"AscendersBane curses.AscendersBane","Strike_G green.Strike_Green","Defend_G green.Defend_Green","Neutralize green.Neutralize","Survivor green.Survivor","Burn status.Burn","Dazed status.Dazed","Slimed status.Slimed","Wound status.Wound","Void status.VoidCard"}){
            String[] r=pair.split(" ");classes.put(r[0],P+"cards."+r[1]);
        }
    }
    static AbstractCard card(String name)throws Exception{return (AbstractCard)Class.forName(classes.get(name)).newInstance();}
    static Field field(Class<?> cls,String n)throws Exception{Field f=cls.getDeclaredField(n);f.setAccessible(true);return f;}
    static Method method(Class<?> cls,String n,Class<?>... types)throws Exception{Method m=cls.getDeclaredMethod(n,types);m.setAccessible(true);return m;}
    static List<AbstractGameAction> queue=new ArrayList<>();
    static class Collector extends GameActionManager {
        public void addToBottom(AbstractGameAction action){queue.add(action);}
        public void addToTop(AbstractGameAction action){queue.add(0,action);}
    }
    static void start(long seed,int floor)throws Exception{
        AbstractDungeon.ascensionLevel=20; AbstractDungeon.aiRng=new Random(seed+floor);
        AbstractDungeon.shuffleRng=new Random(seed+floor); AbstractDungeon.cardRandomRng=new Random(seed+floor);
        AbstractDungeon.actionManager=RetailBox.shell(Collector.class);
        p=RetailBox.shell(TheSilent.class);AbstractDungeon.player=p;
        p.currentHealth=p.maxHealth=66;p.isPlayer=true;p.stance=RetailBox.shell(NeutralStance.class);p.drawX=0;
        p.hand=RetailBox.group();p.drawPile=RetailBox.group();p.discardPile=RetailBox.group();p.exhaustPile=RetailBox.group();
        p.relics=new ArrayList<>();p.blights=new ArrayList<>();p.powers=new ArrayList<>();p.orbs=new ArrayList<>();p.hb=RetailBox.shell(Hitbox.class);
        p.drawPile.addToTop(card("AscendersBane"));for(String id:p.getStartingDeck())p.drawPile.addToTop(card(id));
        p.drawPile.shuffle(); EnergyPanel.totalCount=3;turn=1;draw(7);
        enemies=heart?new AbstractMonster[]{RetailBox.shell(CorruptHeart.class)}:
                    new AbstractMonster[]{RetailBox.shell(SpireShield.class),RetailBox.shell(SpireSpear.class)};
        AbstractRoom room=RetailBox.shell(MonsterRoom.class);
        field(AbstractDungeon.class,"currMapNode").set(null,RetailBox.shell(MapRoomNode.class));
        AbstractDungeon.getCurrMapNode().setRoom(room);
        room.phase=AbstractRoom.RoomPhase.COMBAT;room.monsters=RetailBox.shell(MonsterGroup.class);
        room.monsters.monsters=new ArrayList<>(Arrays.asList(enemies));
        for(int i=0;i<enemies.length;i++){
            AbstractMonster e=enemies[i];e.hb=RetailBox.shell(Hitbox.class);
            e.drawX=i==0&&!heart?-500:500;e.moveHistory=new ArrayList<>();e.powers=new ArrayList<>();e.damage=new ArrayList<>();
            e.maxHealth=e.currentHealth=heart?800:(i==0?125:180);
            if(heart){field(CorruptHeart.class,"isFirstMove").setBoolean(e,true);field(CorruptHeart.class,"bloodHitCount").setInt(e,15);}
            if(e instanceof SpireSpear)field(SpireSpear.class,"skewerCount").setInt(e,4);
            for(int n:heart?new int[]{45,2}:(i==0?new int[]{14,38}:new int[]{6,10}))e.damage.add(new DamageInfo(e,n));
            e.rollMove();
        }
        if(heart){
            AbstractPower power=new BeatOfDeathPower(enemies[0],2);enemies[0].powers.add(power);
        }else{for(AbstractMonster e:enemies){e.usePreBattleAction();drain();}}
    }
    static void draw(int count){
        for(int j=0;j<count;j++){
            if(p.drawPile.isEmpty()){
                p.drawPile.group.addAll(p.discardPile.group);p.discardPile.group.clear();p.drawPile.shuffle();
            }
            AbstractCard c=p.drawPile.getTopCard();p.drawPile.removeCard(c);p.hand.addToTop(c);
            if(c.cardID.equals("Void")) EnergyPanel.totalCount--;
        }
    }
    static EnemyMoveInfo move(AbstractMonster e)throws Exception{return (EnemyMoveInfo)field(AbstractMonster.class,"move").get(e);}
    static int damage(AbstractMonster e,int base)throws Exception{
        method(AbstractMonster.class,"calculateDamage",int.class).invoke(e,base);
        return field(AbstractMonster.class,"intentDmg").getInt(e);
    }
    static void take(AbstractCreature target,int amount){
        int paid=Math.min(target.currentBlock,amount);target.currentBlock-=paid;
        target.currentHealth=Math.max(0,target.currentHealth-amount+paid);
    }
    static void drain()throws Exception{
        while(!queue.isEmpty()){
            AbstractGameAction a=queue.remove(0);actionsRun++;
            if(a instanceof DamageAction){
                DamageInfo d=(DamageInfo)field(DamageAction.class,"info").get(a);
                take(a.target,d.owner instanceof AbstractMonster&&d.type==DamageInfo.DamageType.NORMAL?damage((AbstractMonster)d.owner,d.base):d.output);
            }else if(a instanceof ApplyPowerAction){
                AbstractPower value=(AbstractPower)field(ApplyPowerAction.class,"powerToApply").get(a);
                AbstractPower old=a.target.getPower(value.ID);
                if(old==null)a.target.powers.add(value);else old.stackPower(a.amount);
            }else if(a instanceof ReducePowerAction){
                String id=(String)field(a.getClass(),"powerID").get(a);
                AbstractPower pow=a.target.getPower(id);
                if(pow.amount<=a.amount)a.target.powers.remove(pow);else pow.reducePower(a.amount);
            }else if(a instanceof GainBlockAction){a.target.currentBlock+=a.amount;}
            else if(a instanceof MakeTempCardInDrawPileAction){
                AbstractCard c=(AbstractCard)field(a.getClass(),"cardToMake").get(a);
                boolean random=field(a.getClass(),"randomSpot").getBoolean(a);
                for(int i=0;i<a.amount;i++){if(random)p.drawPile.addToRandomSpot(card(c.cardID));else p.drawPile.addToTop(card(c.cardID));}
            }else if(a instanceof RollMoveAction){
                a.update();
            }else if(!(a instanceof ChangeStateAction||a instanceof com.megacrit.cardcrawl.actions.utility.WaitAction||
                    a instanceof com.megacrit.cardcrawl.actions.animations.VFXAction))throw new AssertionError(a.getClass());
            if(p.currentHealth<=0){queue.clear();return;}
        }
    }
    static String ids(CardGroup g){return String.join(",",RetailBox.ids(g));}
    static void show()throws Exception{
        ArrayList<String> intent=new ArrayList<>(),hp=new ArrayList<>(),block=new ArrayList<>(),mask=new ArrayList<>();
        for(AbstractMonster e:enemies){
            EnemyMoveInfo m=move(e);int dmg=m.baseDamage<0?0:damage(e,m.baseDamage);
            int hits=m.baseDamage<0?0:m.isMultiDamage?m.multiplier:1;
            intent.add(m.intent.name()+":"+dmg+":"+hits);hp.add(""+e.currentHealth);block.add(""+e.currentBlock);
        }
        for(int i=0;i<p.hand.size();i++){
            AbstractCard c=p.hand.group.get(i);
            if(c.target==AbstractCard.CardTarget.ENEMY){
                for(int j=0;j<enemies.length;j++)if(c.canUse(p,enemies[j]))mask.add(""+(10+10*j+i));
            }else if(c.canUse(p,null))mask.add(""+i);
        }
        mask.add("170");
        System.out.println(String.join("\t","FRAME",""+turn,""+p.currentHealth,""+p.currentBlock,""+EnergyPanel.totalCount,
            ids(p.hand),ids(p.drawPile),ids(p.discardPile),ids(p.exhaustPile),String.join(",",intent),String.join(",",hp),
            String.join(",",block),String.join(",",mask)));
    }
    static int choose(){
        if(policy.equals("pass"))return 170;
        for(String name:new String[]{"Strike_G","Defend_G","Slimed"})
            for(int i=0;i<p.hand.size();i++){
                AbstractCard c=p.hand.group.get(i);if(!c.cardID.equals(name))continue;
                int target=policy.equals("right")?enemies.length-1:0;
                if(c.target==AbstractCard.CardTarget.ENEMY){if(c.canUse(p,enemies[target]))return 10+target*10+i;}
                else if(c.canUse(p,null))return i;
            }
        return 170;
    }
    static void play(int action)throws Exception{
        AbstractCard c=p.hand.group.get(action%10);
        AbstractMonster target=action<10?null:enemies[action/10-1];
        if(!c.canUse(p,target))throw new AssertionError("unplayable");
        if(!heart&&target!=null)p.flipHorizontal=target.drawX<p.drawX;
        c.calculateCardDamage(target);p.hand.removeCard(c);
        EnergyPanel.totalCount-=c.costForTurn;c.use(p,target);
        if(heart)enemies[0].getPower("BeatOfDeath").onAfterUseCard(c,null);
        drain();
        (c.exhaust?p.exhaustPile:p.discardPile).addToTop(c);
    }
    static void end()throws Exception{
        AbstractDungeon.actionManager.turnHasEnded=true;
        for(AbstractCard c:p.hand.group){
            if(c.cardID.equals("Burn")){c.dontTriggerOnUseCard=true;c.use(p,null);drain();}
        }
        for(int j=p.hand.size()-1;j>=0;j--){
            AbstractCard c=p.hand.group.get(j);p.hand.removeCard(c);
            (c.isEthereal?p.exhaustPile:p.discardPile).addToTop(c);
        }
        for(AbstractMonster e:enemies)e.currentBlock=0;
        for(AbstractMonster e:enemies){
            e.nextMove=move(e).nextMove;e.takeTurn();drain();if(p.currentHealth<=0)return;
        }
        for(AbstractPower power:new ArrayList<AbstractPower>(p.powers)){
            if(power instanceof VulnerablePower||power instanceof WeakPower||power instanceof FrailPower){power.atEndOfRound();drain();}
        }
        AbstractDungeon.actionManager.turnHasEnded=false;turn++;p.currentBlock=0;EnergyPanel.totalCount=3;draw(5);
    }
    public static void main(String[] args)throws Exception{
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        for(String name:classes.values())RetailBox.set(Class.forName(name),"cardStrings",new CardStrings());
        for(String n:new String[]{"Vulnerable","Weak","Frail","Strength","Surrounded","Artifact","BeatOfDeath"}){
            Class<?> c=Class.forName(P+"powers."+n+"Power");
            com.megacrit.cardcrawl.localization.PowerStrings labels=new com.megacrit.cardcrawl.localization.PowerStrings();labels.DESCRIPTIONS=new String[25];
            RetailBox.set(c,"powerStrings",labels);
            if(!n.equals("Surrounded"))RetailBox.set(c,"DESCRIPTIONS",labels.DESCRIPTIONS);
        }
        RetailBox.set(AbstractCard.class,"TEXT",new String[20]);
        com.megacrit.cardcrawl.helpers.CardLibrary.cards=new HashMap<>();
        RetailBox.set(com.megacrit.cardcrawl.unlock.UnlockTracker.class,"logger",org.apache.logging.log4j.LogManager.getLogger("R7"));
        for(String id:classes.keySet()){AbstractCard c=card(id);c.isSeen=true;com.megacrit.cardcrawl.helpers.CardLibrary.cards.put(id,c);}
        for(int i=0;i<args.length;i+=4){
            heart=args[i].equals("heart");policy=args[i+3];queue.clear();actionsRun=0;
            System.out.println("BEGIN\t"+args[i]+"\t"+args[i+1]+"\t"+args[i+2]+"\t"+policy);
            start(Long.parseLong(args[i+1]),Integer.parseInt(args[i+2]));
            for(int n=0;n<100&&p.currentHealth>0;n++){
                show();int action=choose();System.out.println("ACTION\t"+action);
                if(action==170)end();else play(action);
            }
            if(p.currentHealth!=0)throw new AssertionError("terminal not reached");
            System.out.println("END\t"+p.currentHealth+"\t"+actionsRun);
        }
    }
}
