import java.lang.reflect.*;
import java.util.*;
import com.badlogic.gdx.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.actions.unique.AttackFromDeckToHandAction;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.colorless.SecretWeapon;
import com.megacrit.cardcrawl.cards.green.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.relics.GremlinHorn;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.screens.select.*;
import sun.misc.Unsafe;

public class RetailFollowing{
    static List<AbstractGameAction> queue=new ArrayList<>();
    public static class Queue extends GameActionManager{public void addToBottom(AbstractGameAction a){queue.add(a);}}
    public static class Horn extends GremlinHorn{int calls;public void onMonsterDeath(AbstractMonster m){calls++;}}
    public static class PositiveHorn extends GremlinHorn{public void flash(){}}
    public static class Selected extends Strike_Green{public void unhover(){}}
    public static class Hand extends CardGroup{
        Hand(){super(CardGroupType.HAND);}
        public void refreshHandLayout(){} public void applyPowers(){}
    }
    public static class DiscardHand extends Hand{
        AbstractCard received;
        public void moveToDiscardPile(AbstractCard c){received=c;}
    }
    public static class Slime extends SlimeBoss{public void healthBarUpdatedEvent(){}}
    static void check(boolean b){if(!b)throw new AssertionError("Original physical mismatch");}
    static void value(Class<?> cls,Object obj,String field,Object v)throws Exception{
        Field f=cls.getDeclaredField(field);f.setAccessible(true);f.set(obj,v);
    }
    public static void main(String[] args)throws Exception{
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},
            (p,m,a)->{if(!m.getName().equals("getDeltaTime"))throw new AssertionError(m.getName());return 0.02f;});
        TheSilent player=RetailBox.shell(TheSilent.class);player.relics=new ArrayList<>();player.powers=new ArrayList<>();player.isPlayer=true;
        AbstractDungeon.player=player;AbstractDungeon.actionManager=RetailBox.shell(Queue.class);
        value(AbstractDungeon.class,null,"currMapNode",RetailBox.shell(MapRoomNode.class));
        AbstractRoom room=RetailBox.shell(MonsterRoom.class);room.phase=AbstractRoom.RoomPhase.COMBAT;
        AbstractDungeon.getCurrMapNode().setRoom(room);
        Horn horn=RetailBox.shell(Horn.class);player.relics.add(horn);
        for(int hp:new int[]{49,59}){
            Slime boss=RetailBox.shell(Slime.class);
            boss.currentHealth=hp;boss.maxHealth=150;boss.powers=new ArrayList<>();
            SpikeSlime_L live=RetailBox.shell(SpikeSlime_L.class);live.currentHealth=live.maxHealth=hp;
            room.monsters=new MonsterGroup(new AbstractMonster[]{live,boss});
            new SuicideAction(boss,false).update();
            check(boss.currentHealth==0&&boss.isDying&&horn.calls==0&&queue.isEmpty());
            System.out.println("SPLIT\t"+hp+"\t"+boss.currentHealth+"\t"+horn.calls);
        }
        AbstractDungeon.gridSelectScreen=RetailBox.shell(GridCardSelectScreen.class);AbstractDungeon.gridSelectScreen.selectedCards=new ArrayList<>();
        for(int pick=0;pick<3;pick++){
            player.drawPile=RetailBox.group();player.hand=new Hand();
            Selected[] cards=new Selected[3];
            for(int i=0;i<3;i++){cards[i]=RetailBox.shell(Selected.class);cards[i].type=AbstractCard.CardType.ATTACK;player.drawPile.group.add(cards[i]);}
            Selected picked=cards[pick];
            queue.clear();RetailBox.shell(SecretWeapon.class).use(player,null);
            check(queue.size()==1&&queue.get(0) instanceof AttackFromDeckToHandAction);
            AbstractGameAction action=queue.get(0);
            value(AbstractGameAction.class,action,"duration",-1f);
            AbstractDungeon.gridSelectScreen.selectedCards.add(picked);
            action.update();
            check(player.hand.size()==1&&player.hand.group.get(0)==picked&&player.drawPile.size()==2&&
                  !player.drawPile.group.contains(picked)&&AbstractDungeon.gridSelectScreen.selectedCards.isEmpty());
            System.out.println("DRAW\t"+pick+"\t"+player.hand.size()+"\t"+player.drawPile.size());
        }
        AbstractDungeon.handCardSelectScreen=RetailBox.shell(HandCardSelectScreen.class);
        for(int pick=0;pick<3;pick++){
            player.hand=new DiscardHand();player.discardPile=RetailBox.group();player.drawPile=RetailBox.group();
            Selected[] cards=new Selected[3];
            for(int i=0;i<3;i++){cards[i]=RetailBox.shell(Selected.class);player.hand.group.add(cards[i]);}
            queue.clear();Survivor survivor=RetailBox.shell(Survivor.class);survivor.block=6;survivor.use(player,null);
            check(queue.size()==2&&queue.get(0) instanceof GainBlockAction&&queue.get(0).amount==6&&
                  queue.get(1) instanceof DiscardAction&&queue.get(1).amount==1);
            AbstractGameAction action=queue.get(1);
            value(AbstractGameAction.class,action,"duration",-1f);
            AbstractDungeon.handCardSelectScreen.selectedCards=RetailBox.group();
            AbstractDungeon.handCardSelectScreen.selectedCards.group.add(cards[pick]);
            AbstractDungeon.handCardSelectScreen.wereCardsRetrieved=false;
            int previous=GameActionManager.totalDiscardedThisTurn;
            action.update();
            check(((DiscardHand)player.hand).received==cards[pick]&&
                  AbstractDungeon.handCardSelectScreen.wereCardsRetrieved&&GameActionManager.totalDiscardedThisTurn==previous+1);
            System.out.println("DISCARD\t"+pick+"\t"+survivor.block+"\t"+action.amount);
        }
        PositiveHorn positive=RetailBox.shell(PositiveHorn.class);
        SpikeSlime_M fallen=RetailBox.shell(SpikeSlime_M.class);fallen.currentHealth=0;fallen.isDying=true;
        SpikeSlime_M survivor=RetailBox.shell(SpikeSlime_M.class);survivor.currentHealth=17;
        room.monsters=new MonsterGroup(new AbstractMonster[]{survivor,fallen});
        queue.clear();positive.onMonsterDeath(fallen);
        Field amount=GainEnergyAction.class.getDeclaredField("energyGain");amount.setAccessible(true);
        check(queue.size()==3&&queue.get(1) instanceof GainEnergyAction&&amount.getInt(queue.get(1))==1&&
              queue.get(2) instanceof DrawCardAction&&queue.get(2).amount==1);
        System.out.println("HORN\t1\t1");
        queue.clear();positive.onMonsterDeath(survivor);check(queue.isEmpty());
        survivor.isDying=true;survivor.currentHealth=0;positive.onMonsterDeath(fallen);check(queue.isEmpty());
        System.out.println("HORN_REJECT\tliving\tlast");
        player.relics.clear();Predator predator=RetailBox.shell(Predator.class);predator.damage=15;predator.damageTypeForTurn=DamageInfo.DamageType.NORMAL;
        RetailBox.set(com.megacrit.cardcrawl.powers.DrawCardNextTurnPower.class,"DESCRIPTIONS",new String[]{"","",""});
        queue.clear();predator.use(player,fallen);
        check(queue.size()==2&&queue.get(0) instanceof DamageAction&&queue.get(0).target==fallen&&
              queue.get(1) instanceof ApplyPowerAction&&queue.get(1).target==player&&queue.get(1).amount==2);
        System.out.println("PREDATOR\t15\t2");
    }
}
