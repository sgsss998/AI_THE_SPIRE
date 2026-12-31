import javassist.*;
import java.util.*;
import java.util.jar.*;
public class RelicRewards {
  public static void main(String[] args)throws Exception{
    String base="com.megacrit.cardcrawl.relics.AbstractRelic";
    ClassPool pool=ClassPool.getDefault();pool.insertClassPath(args[0]);
    try(JarFile jar=new JarFile(args[0])){
      Enumeration<JarEntry> entries=jar.entries();
      while(entries.hasMoreElements()){
        String path=entries.nextElement().getName();
        if(!path.startsWith("com/megacrit/cardcrawl/relics/")||path.contains("$")||!path.endsWith(".class"))continue;
        CtClass type=pool.get(path.substring(0,path.length()-6).replace('/','.'));
        if(!type.subtypeOf(pool.get(base))||Modifier.isAbstract(type.getModifiers()))continue;
        String id;
        try{id=(String)type.getDeclaredField("ID").getConstantValue();}catch(NotFoundException missing){continue;}
        if(id==null)continue;
        boolean ordinary=true;
        for(String hook:new String[]{"onSpendGold","onLoseGold"})
          ordinary &= type.getMethod(hook,"()V").getDeclaringClass().getName().equals(base);
        ordinary &= type.getMethod("changeNumberOfCardsInReward","(I)I").getDeclaringClass().getName().equals(base);
        for(String hook:new String[]{"onPreviewObtainCard","onObtainCard"})
          ordinary &= type.getMethod(hook,"(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V").getDeclaringClass().getName().equals(base);
        ordinary &= type.getMethod("onMasterDeckChange","()V").getDeclaringClass().getName().equals(base);
        System.out.println("RELIC\t"+id+"\t"+type.getSimpleName()+"\t"+ordinary);
      }
    }
  }
}
