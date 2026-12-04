import java.util.*;
import java.util.jar.JarFile;
import java.util.jar.JarEntry;
import javassist.*;

/** Read the installed game's class files, without initializing any game state. */
public class LootHooks {
    public static void main(String[] args) throws Exception {
        ClassPool pool=new ClassPool(true);
        pool.insertClassPath(args[0]);
        try(JarFile jar=new JarFile(args[0])) {
            Enumeration<JarEntry> entries=jar.entries();
            while(entries.hasMoreElements()) {
                String path=entries.nextElement().getName();
                if(path.contains("$") || !path.endsWith(".class"))continue;
                boolean relic=path.startsWith("com/megacrit/cardcrawl/relics/");
                if(!relic && !path.startsWith("com/megacrit/cardcrawl/potions/"))continue;
                CtClass c=pool.get(path.replace('/','.').replace(".class",""));
                if(Modifier.isAbstract(c.getModifiers()) || c.isInterface())continue;
                CtClass family=pool.get("com.megacrit.cardcrawl."+(relic?"relics.AbstractRelic":"potions.AbstractPotion"));
                if(!c.subtypeOf(family))continue;
                String id=null;
                for(CtField f:c.getDeclaredFields())
                    if((f.getName().equals("ID") || f.getName().equals("POTION_ID")) && f.getConstantValue() instanceof String)
                        id=(String)f.getConstantValue();
                if(id==null)continue;
                StringBuilder line=new StringBuilder(relic?"relic":"potion");
                line.append('\t').append(id).append('\t').append(c.getSimpleName());
                String[] methods=relic?new String[]{"onPreviewObtainCard","onObtainCard","onMasterDeckChange","changeRareCardRewardChance","changeUncommonCardRewardChance","onGainGold"}:new String[]{"canUse","canDiscard"};
                for(String method:methods) {
                    String desc=method.contains("ObtainCard")?"(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V":method.contains("RewardChance")?"(I)I":relic?"()V":"()Z";
                    line.append('\t').append(c.getMethod(method,desc).getDeclaringClass().getSimpleName());
                }
                System.out.println(line);
            }
        }
    }
}
