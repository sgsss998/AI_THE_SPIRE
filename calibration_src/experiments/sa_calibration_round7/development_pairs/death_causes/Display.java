import javassist.*;
public class Display {
    static void save(CtClass c,String dir) throws Exception { byte[] bytes=c.toBytecode(); java.nio.file.Path f=java.nio.file.Paths.get(dir,c.getName().replace('.','/')+".class"); java.nio.file.Files.createDirectories(f.getParent()); java.nio.file.Files.write(f,bytes); }
    public static void main(String[] args)throws Exception{
        ClassPool p=new ClassPool(true);p.insertClassPath(args[0]);p.insertClassPath(args[1]);
        for(String name:new String[]{"StrikeEffect","HbBlockBrokenEffect","BlockedWordEffect","FlashAtkImgEffect"}){
            CtClass c=p.get("com.megacrit.cardcrawl.vfx.combat."+name);
            for(CtConstructor ctor:c.getDeclaredConstructors())ctor.setBody("{}");save(c,args[1]);
        }
        String[][] visuals={{"com.megacrit.cardcrawl.helpers.ScreenShake","shake"},{"com.megacrit.cardcrawl.vfx.TintEffect","changeColor"},
        {"com.megacrit.cardcrawl.monsters.AbstractMonster","useStaggerAnimation"},{"com.megacrit.cardcrawl.core.AbstractCreature","healthBarUpdatedEvent"}};
        for(String[] item:visuals){CtClass c=p.get(item[0]);for(CtMethod m:c.getDeclaredMethods(item[1]))m.setBody("{}");save(c,args[1]);}
        CtClass c=p.get("com.megacrit.cardcrawl.audio.SoundMaster");for(CtMethod m:c.getDeclaredMethods("play"))m.setBody("{return -1L;}");save(c,args[1]);
    }
}
