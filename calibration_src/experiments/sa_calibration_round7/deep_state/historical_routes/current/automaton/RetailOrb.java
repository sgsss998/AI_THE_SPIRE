import java.lang.reflect.*;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.megacrit.cardcrawl.monsters.city.BronzeOrb;
import com.megacrit.cardcrawl.actions.common.SuicideAction;
import com.megacrit.cardcrawl.relics.OrnamentalFan;
import sun.misc.Unsafe;
public class RetailOrb {
    static class Orb extends BronzeOrb {
        Orb(){super(0,0,0);}
        boolean called;
        public void die(boolean trigger){called=true;}
        public void healthBarUpdatedEvent(){}
    }
    public static void main(String[] args) throws Exception {
        Field u=Unsafe.class.getDeclaredField("theUnsafe");u.setAccessible(true);RetailBox.memory=(Unsafe)u.get(null);
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},
            (p,m,a)->{if(!m.getName().equals("getDeltaTime"))throw new AssertionError(m.getName());return 0.02f;});
        for(int hp:new int[]{42,44}){
            Orb orb=RetailBox.shell(Orb.class);orb.currentHealth=hp;orb.gold=12;
            SuicideAction a=new SuicideAction(orb);a.update();
            if(!orb.called || orb.currentHealth!=0 || orb.gold!=0 || !a.isDone)throw new AssertionError();
            System.out.println("ORB\t"+hp+"\t"+orb.currentHealth+"\t"+orb.gold);
        }
        OrnamentalFan fan=RetailBox.shell(OrnamentalFan.class);fan.counter=1;fan.onVictory();
        if(fan.counter!=-1)throw new AssertionError();
        System.out.println("FAN\t"+fan.counter);
    }
}
