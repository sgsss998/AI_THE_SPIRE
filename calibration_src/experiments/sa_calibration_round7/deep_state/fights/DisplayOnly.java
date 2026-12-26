import javassist.*;
import javassist.bytecode.*;
import java.util.zip.*;
import java.io.*;
import java.util.*;
/** Stand-ins only for the texture/audio/animation-facing surface of the temporary retail classes. */
public class DisplayOnly {
    static final String P="com.megacrit.cardcrawl.";
    static void save(CtClass cls,String dir)throws Exception{
        File target=new File(dir,cls.getName().replace('.','/')+".class");
        target.getParentFile().mkdirs();
        try(DataOutputStream out=new DataOutputStream(new FileOutputStream(target))){cls.getClassFile().write(out);}
        cls.detach();
    }
    static void verifyRules(String jar,String dir)throws Exception{
        try(ZipFile zip=new ZipFile(jar)){
            String[] classes={"cards.AbstractCard","cards.CardGroup","cards.green.Strike_Green","cards.green.Defend_Green",
                "cards.status.Burn","monsters.AbstractMonster","monsters.ending.SpireShield","monsters.ending.SpireSpear",
                "monsters.ending.CorruptHeart","powers.AbstractPower","powers.BeatOfDeathPower","powers.WeakPower","powers.VulnerablePower"};
            for(String name:classes){
                String path=(P+name).replace('.','/')+".class";
                File local=new File(dir,path);
                if(!local.exists())continue;
                ClassFile old=new ClassFile(new DataInputStream(zip.getInputStream(zip.getEntry(path))));
                ClassFile actual;
                try(DataInputStream in=new DataInputStream(new FileInputStream(local))){actual=new ClassFile(in);}
                for(Object item:old.getMethods()){
                    MethodInfo mi=(MethodInfo)item;
                    if(mi.isStaticInitializer()||mi.getCodeAttribute()==null)continue;
                    if(name.equals("cards.AbstractCard")&&mi.isConstructor())continue;
                    if(name.equals("powers.AbstractPower")&&Arrays.asList("flash","flashWithoutSound","loadRegion").contains(mi.getName()))continue;
                    boolean same=false;
                    for(Object replacement:actual.getMethods()){
                        MethodInfo revised=(MethodInfo)replacement;
                        if(mi.getName().equals(revised.getName())&&mi.getDescriptor().equals(revised.getDescriptor()))
                            same=Arrays.equals(mi.getCodeAttribute().getCode(),revised.getCodeAttribute().getCode());
                    }
                    if(!same)throw new AssertionError(name+"."+mi.getName());
                }
            }
        }
    }
    public static void main(String[] args)throws Exception {
        ClassPool pool=new ClassPool(true);
        pool.insertClassPath(args[0]);pool.insertClassPath(args[1]);
        CtClass power=pool.get(P+"powers.AbstractPower");
        for(String name:new String[]{"loadRegion","flash","flashWithoutSound"})
            for(CtMethod m:power.getDeclaredMethods(name)) m.setBody("{}");
        save(power,args[1]);
        CtClass card=pool.get(P+"cards.AbstractCard");
        for(CtConstructor k:card.getDeclaredConstructors()){
            if(k.getParameterTypes().length==9)
                k.setBody("{this.cardID=$1;this.name=$2;this.cost=$4;this.costForTurn=$4;this.type=$6;this.color=$7;this.rarity=$8;this.target=$9;this.tags=new java.util.ArrayList();this.baseDamage=-1;this.baseBlock=-1;this.damageTypeForTurn=com.megacrit.cardcrawl.cards.DamageInfo.DamageType.NORMAL;}");
        }
        save(card,args[1]);
        for(String name:new String[]{"vfx.combat.HeartMegaDebuffEffect","vfx.combat.BloodShotEffect","vfx.combat.ViceCrushEffect","vfx.combat.HeartBuffEffect","vfx.BorderFlashEffect"}){
            CtClass effect=pool.get(P+name);
            for(CtConstructor k:effect.getDeclaredConstructors())k.setBody("{}");
            save(effect,args[1]);
        }
        verifyRules(args[0],args[1]);
    }
}
