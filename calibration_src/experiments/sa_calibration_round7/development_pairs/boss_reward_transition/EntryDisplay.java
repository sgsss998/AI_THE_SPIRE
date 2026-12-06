import javassist.*;
import java.nio.file.*;
public class EntryDisplay{
    static void save(CtClass c,String dst)throws Exception{
        byte[] bytes=c.toBytecode();Path f=Paths.get(dst,c.getName().replace('.','/')+".class");Files.createDirectories(f.getParent());Files.write(f,bytes);
    }
    public static void main(String[] args)throws Exception{
        ClassPool cp=new ClassPool(true);cp.insertClassPath(args[0]);cp.insertClassPath(args[1]);
        CtClass c=cp.get("com.megacrit.cardcrawl.relics.AbstractRelic");
        for(CtMethod m:c.getDeclaredMethods("flash"))m.setBody("{}");save(c,args[1]);
        c=cp.get("com.megacrit.cardcrawl.core.AbstractCreature");
        for(CtMethod m:c.getDeclaredMethods("healthBarUpdatedEvent"))m.setBody("{}");save(c,args[1]);
        c=cp.get("com.megacrit.cardcrawl.ui.panels.TopPanel");for(CtMethod m:c.getDeclaredMethods("panelHealEffect"))m.setBody("{}");save(c,args[1]);
        c=cp.get("com.megacrit.cardcrawl.vfx.combat.HealEffect");for(CtConstructor k:c.getDeclaredConstructors())k.setBody("{}");save(c,args[1]);
    }
}
