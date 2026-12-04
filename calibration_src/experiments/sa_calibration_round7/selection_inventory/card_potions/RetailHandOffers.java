import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.actions.AbstractGameAction;
import com.megacrit.cardcrawl.screens.CardRewardScreen;
import com.megacrit.cardcrawl.core.Settings;
import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Graphics;
import com.megacrit.cardcrawl.actions.unique.DiscoveryAction;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.random.Random;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.jar.*;
import javassist.*;
import javassist.bytecode.*;
import sun.misc.Unsafe;

public final class RetailHandOffers {
    static Map<String,String[]> properties(String file) throws Exception {
        ClassPool pool=new ClassPool(true);pool.insertClassPath(file);
        Map<String,String[]> map=new HashMap<>();
        try(JarFile jar=new JarFile(file)){
            for(Enumeration<JarEntry> it=jar.entries();it.hasMoreElements();){
                String name=it.nextElement().getName();
                if(!name.matches("com/megacrit/cardcrawl/cards/(green|colorless)/[^$]*\\.class"))continue;
                CtClass c=pool.get(name.replace('/','.').replace(".class",""));
                String cardID=(String)c.getDeclaredField("ID").getConstantValue();
                Set<String> types=new HashSet<>();boolean heal=false;
                for(CtConstructor cons:c.getDeclaredConstructors()){
                    MethodInfo m=cons.getMethodInfo();ConstPool constants=m.getConstPool();CodeIterator ops=m.getCodeAttribute().iterator();
                    while(ops.hasNext()){
                        int pos=ops.next();if(ops.byteAt(pos)!=178)continue;
                        int ref=ops.u16bitAt(pos+1);String owner=constants.getFieldrefClassName(ref),field=constants.getFieldrefName(ref);
                        if(owner.endsWith("AbstractCard$CardType"))types.add(field);
                        if(owner.endsWith("AbstractCard$CardTags") && field.equals("HEALING"))heal=true;
                    }
                }
                if(types.size()!=1)throw new IllegalStateException(cardID+" "+types);
                map.put(cardID,new String[]{types.iterator().next(),String.valueOf(heal)});
            }
        }
        return map;
    }
    static class OriginalPicker extends CardRewardScreen {
        public void customCombatOpen(ArrayList<AbstractCard> cards,String text,boolean colorless) {
            // Only the frame renderer is replaced; run all update/generation/tick methods in the original jar.
        }
    }
    static String afterSkip(String type,String[] w,int hz) throws Exception {
        Field time=Settings.class.getDeclaredField("ACTION_DUR_FAST");
        RetailBox.memory.putFloat(RetailBox.memory.staticFieldBase(time),RetailBox.memory.staticFieldOffset(time),0.25f);
        RetailBox.set(CardRewardScreen.class,"TEXT",new String[]{"","select"});
        Gdx.graphics=(Graphics)Proxy.newProxyInstance(Graphics.class.getClassLoader(),new Class[]{Graphics.class},
            (proxy,method,args)->{if(method.getName().equals("getDeltaTime"))return 1.0f/hz;
                throw new UnsupportedOperationException(method.getName());});
        AbstractDungeon.cardRewardScreen=RetailBox.shell(OriginalPicker.class);
        Random rng=new Random(1L);rng.random.setState(Long.parseUnsignedLong(w[2]),Long.parseUnsignedLong(w[3]));
        rng.counter=Integer.parseInt(w[4]);AbstractDungeon.cardRandomRng=rng;
        DiscoveryAction a=type.equals("COLORLESS")?new DiscoveryAction(true,1):new DiscoveryAction(AbstractCard.CardType.valueOf(type),1);
        int updates=0;while(!a.isDone && updates<100){a.update();++updates;}
        if(!a.isDone)throw new IllegalStateException("Original animation did not finish");
        return updates+"	"+Long.toUnsignedString(rng.random.getState(0))+"	"+Long.toUnsignedString(rng.random.getState(1))+"	"+rng.counter;
    }
    public static void main(String[] args) throws Exception {
        Field unsafe=Unsafe.class.getDeclaredField("theUnsafe");unsafe.setAccessible(true);RetailBox.memory=(Unsafe)unsafe.get(null);
        Map<String,String[]> props=properties(args[0]);
        AbstractDungeon.srcCommonCardPool=RetailBox.group();AbstractDungeon.srcUncommonCardPool=RetailBox.group();
        AbstractDungeon.srcRareCardPool=RetailBox.group();AbstractDungeon.srcColorlessCardPool=RetailBox.group();
        for(String line:Files.readAllLines(Paths.get(args[1]))){
            String[] cols=line.split("\t");String id=cols[1];String[] p=props.get(id);
            if(p==null)throw new IllegalStateException("Missing original card type "+id);
            AbstractCard card=RetailBox.card(id);card.type=AbstractCard.CardType.valueOf(p[0]);
            card.tags=new ArrayList<>();if(Boolean.parseBoolean(p[1]))card.tags.add(AbstractCard.CardTags.HEALING);
            CardGroup group=cols[0].equals("common")?AbstractDungeon.srcCommonCardPool:cols[0].equals("uncommon")?AbstractDungeon.srcUncommonCardPool:
                cols[0].equals("rare")?AbstractDungeon.srcRareCardPool:AbstractDungeon.srcColorlessCardPool;
            if(cols[0].equals("common"))group.addToBottom(card);else group.group.add(card);
        }
        DiscoveryAction discovery=RetailBox.shell(DiscoveryAction.class);
        Method typed=DiscoveryAction.class.getDeclaredMethod("generateCardChoices", AbstractCard.CardType.class);typed.setAccessible(true);
        Method color=DiscoveryAction.class.getDeclaredMethod("generateColorlessCardChoices");color.setAccessible(true);
        for(String line:Files.readAllLines(Paths.get(args[2]))){
            String[] w=line.split("\t");String type=w[1];Random rng=new Random(1L);
            rng.random.setState(Long.parseUnsignedLong(w[2]),Long.parseUnsignedLong(w[3]));rng.counter=Integer.parseInt(w[4]);AbstractDungeon.cardRandomRng=rng;
            Object choices=type.equals("COLORLESS")?color.invoke(discovery):typed.invoke(discovery,AbstractCard.CardType.valueOf(type));
            ArrayList<String> ids=new ArrayList<>();for(Object card:(List<?>)choices)ids.add(((AbstractCard)card).cardID);
            System.out.println("OFFER\t"+w[0]+"\t"+String.join("|",ids)+"\t"+Long.toUnsignedString(rng.random.getState(0))+"\t"+Long.toUnsignedString(rng.random.getState(1))+"\t"+rng.counter);
            for(int hz:new int[]{60,30})
                System.out.println("SKIP\t"+w[0]+"\t"+hz+"\t"+afterSkip(type,w,hz));
        }
    }
}
