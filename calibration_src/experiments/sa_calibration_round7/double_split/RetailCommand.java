import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.cards.green.Strike_Green;
import com.megacrit.cardcrawl.characters.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.potions.*;
import com.megacrit.cardcrawl.rooms.*;
import java.util.*;
import java.io.File;
import java.net.*;
import java.lang.reflect.*;
import sun.misc.Unsafe;
public class RetailCommand{
    public static class ReadyStrike extends Strike_Green{
        public boolean canUse(AbstractPlayer p,AbstractMonster m){return m!=null && !m.isDying;}
    }
    public static class ReadyFire extends FirePotion{public boolean canUse(){return true;}}
    static class Captured extends RuntimeException{}
    static AbstractGameAction last;
    public static class Queue extends GameActionManager{
        public void addToBottom(AbstractGameAction a){last=a;throw new Captured();}
    }
    public static class Recorded extends ArrayList<CardQueueItem>{
        public boolean add(CardQueueItem c){super.add(c);throw new Captured();}
    }
    static Method method(Class<?> mod,String n)throws Exception{
        Method m=mod.getDeclaredMethod(n,String[].class);m.setAccessible(true);return m;
    }
    static void use(Method m,String cmd)throws Exception{
        try{m.invoke(null,(Object)cmd.split(" "));}
        catch(InvocationTargetException e){if(e.getCause() instanceof Captured)return;throw e;}
    }
    public static void main(String[] args)throws Exception{
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);RetailBox.memory=(Unsafe)f.get(null);
        f=AbstractDungeon.class.getDeclaredField("currMapNode");f.setAccessible(true);f.set(null,RetailBox.shell(MapRoomNode.class));
        AbstractDungeon.getCurrMapNode().setRoom(RetailBox.shell(MonsterRoom.class));
        TheSilent hero=RetailBox.shell(TheSilent.class);AbstractDungeon.player=hero;hero.relics=new ArrayList<>();hero.powers=new ArrayList<>();
        List<Class<? extends AbstractMonster>> types=Arrays.asList(SpikeSlime_M.class,SpikeSlime_L.class,SpikeSlime_M.class,AcidSlime_M.class,SlimeBoss.class,AcidSlime_L.class,AcidSlime_M.class);
        ArrayList<AbstractMonster> actors=new ArrayList<>();for(Class<? extends AbstractMonster> type:types){AbstractMonster m=RetailBox.shell(type);m.powers=new ArrayList<>();actors.add(m);}
        MonsterGroup group=new MonsterGroup(actors.get(0));group.monsters.clear();group.monsters.addAll(actors);AbstractDungeon.getCurrRoom().monsters=group;
        for(int i:new int[]{1,4,5})actors.get(i).isDying=true;
        hero.hand=RetailBox.shell(CardGroup.class);hero.hand.group=new ArrayList<>();
        ReadyStrike card=RetailBox.shell(ReadyStrike.class);card.target=AbstractCard.CardTarget.ENEMY;hero.hand.group.add(card);
        ReadyFire potion=RetailBox.shell(ReadyFire.class);potion.targetRequired=true;hero.potions=new ArrayList<>();hero.potions.add(potion);hero.potionSlots=1;
        Queue queue=RetailBox.shell(Queue.class);queue.cardQueue=new Recorded();AbstractDungeon.actionManager=queue;
        File game=null;
        for(String path:System.getProperty("java.class.path").split(File.pathSeparator))if(path.endsWith("desktop-1.0.jar"))game=new File(path).getParentFile();
        if(game==null)throw new AssertionError("Retail jar missing");
        try(URLClassLoader loader=new URLClassLoader(new URL[]{new File(game,"mods/CommunicationMod.jar").toURI().toURL(),new File(game,"mods/BaseMod.jar").toURI().toURL()},RetailCommand.class.getClassLoader())){
            Class<?> mod=loader.loadClass("communicationmod.CommandExecutor");
            Method play=method(mod,"executePlayCommand"),drink=method(mod,"executePotionCommand");
            for(int j:new int[]{0,2,3,6}){
                use(play,"play 1 "+j);CardQueueItem used=queue.cardQueue.get(queue.cardQueue.size()-1);
                if(used.card!=card||used.monster!=actors.get(j))throw new AssertionError("Wrong card or physical target");
                use(drink,"potion use 0 "+j);
                if(!(last instanceof DamageAction)||last.target!=actors.get(j))throw new AssertionError("Wrong potion target");
                System.out.println("RAW_COMMAND\t"+j+"\tplay 1 "+j+"\tpotion use 0 "+j);
            }
        }
    }
}
