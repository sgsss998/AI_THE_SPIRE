import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.CardLibrary;
import com.megacrit.cardcrawl.random.Random;
import java.util.*;
import java.lang.reflect.Field;
import sun.misc.Unsafe;
public class RetailCurse {
    public static void main(String[] args)throws Exception{
        Field field=Unsafe.class.getDeclaredField("theUnsafe");field.setAccessible(true);RetailBox.memory=(Unsafe)field.get(null);
        LinkedHashMap<String,AbstractCard> pool=new LinkedHashMap<>();
        for(int i=3;i<args.length;i++)pool.put(args[i],RetailBox.card(args[i]));
        RetailBox.set(CardLibrary.class,"curses",pool);CardLibrary.cards=pool;
        Random random=new Random(0L);random.random.setState(Long.parseUnsignedLong(args[0]),Long.parseUnsignedLong(args[1]));
        random.counter=Integer.parseInt(args[2]);AbstractDungeon.cardRng=random;
        AbstractCard curse=CardLibrary.getCurse();System.out.println("CURSE\t"+curse.cardID+"\t"+Long.toUnsignedString(random.random.getState(0))+
            "\t"+Long.toUnsignedString(random.random.getState(1))+"\t"+random.counter);
    }
}
