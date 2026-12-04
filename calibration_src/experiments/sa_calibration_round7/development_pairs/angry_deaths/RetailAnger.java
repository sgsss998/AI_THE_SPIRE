import com.megacrit.cardcrawl.actions.AbstractGameAction;
import com.megacrit.cardcrawl.actions.common.ApplyPowerAction;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.localization.PowerStrings;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.MonsterGroup;
import com.megacrit.cardcrawl.powers.*;
import java.nio.file.*;
import java.util.*;

public class RetailAnger {
    public static void main(String[] args) throws Exception {
        RetailBlast.init();
        PowerStrings strings=new PowerStrings();strings.NAME="Strength";strings.DESCRIPTIONS=new String[]{"","","","","","","",""};
        RetailBox.set(StrengthPower.class,"powerStrings",strings);RetailBox.set(StrengthPower.class,"NAME","Strength");RetailBox.set(StrengthPower.class,"DESCRIPTIONS",strings.DESCRIPTIONS);
        TheSilent player=(TheSilent)AbstractDungeon.player;
        for(String line:Files.readAllLines(Paths.get(args[0]))){
            String[] fields=line.split("\t"); int id=Integer.parseInt(fields[0]);
            int hp=Integer.parseInt(fields[1]),strength=Integer.parseInt(fields[2]),stacks=Integer.parseInt(fields[3]);
            AbstractMonster gremlin=RetailBlast.actor("exordium.GremlinWarrior",hp,hp,0);
            AbstractDungeon.getCurrRoom().monsters=new MonsterGroup(new AbstractMonster[]{gremlin,RetailBlast.actor("exordium.GremlinFat",10,10,0)});
            AngryPower angry=RetailBox.shell(AngryPower.class);angry.owner=gremlin;angry.amount=stacks;angry.ID="Angry";gremlin.powers.add(angry);
            StrengthPower power=RetailBox.shell(StrengthPower.class);power.owner=gremlin;power.amount=strength;power.ID="Strength";gremlin.powers.add(power);
            int applied=0,cancelled=0;
            for(int n=4;n<fields.length;n++){
                String[] bits=fields[n].split(",");DamageInfo.DamageType type=DamageInfo.DamageType.valueOf(bits[0]);int lost=Integer.parseInt(bits[1]);
                if(lost<=0||gremlin.isDeadOrEscaped())throw new AssertionError("damaging a dead target "+id);
                RetailBlast.queue.clear();
                int amount=angry.onAttacked(new DamageInfo(player,lost,type),lost);
                if(amount!=lost)throw new AssertionError("damage changed");
                gremlin.currentHealth-=lost;
                gremlin.isDying=gremlin.currentHealth==0;
                if(type==DamageInfo.DamageType.NORMAL){
                    if(RetailBlast.queue.size()!=1||!(RetailBlast.queue.get(0) instanceof ApplyPowerAction))throw new AssertionError("anger did not queue");
                    ApplyPowerAction action=(ApplyPowerAction)RetailBlast.queue.remove(0);
                    if(action.target!=gremlin||action.amount!=stacks)throw new AssertionError("wrong power target or amount");
                    if(gremlin.isDying){
                        int previous=power.amount;action.update();
                        if(!action.isDone||power.amount!=previous)throw new AssertionError("applied to a dying gremlin");
                        cancelled++;
                    }else{
                        power.stackPower(action.amount);applied++;
                    }
                }else if(!RetailBlast.queue.isEmpty())throw new AssertionError("HP loss or thorns raised strength");
            }
            if(!gremlin.isDying||gremlin.currentHealth!=0)throw new AssertionError("not the specified lethal action");
            System.out.println("ANGER\t"+id+"\t"+power.amount+"\t"+applied+"\t"+cancelled);
        }
    }
}
