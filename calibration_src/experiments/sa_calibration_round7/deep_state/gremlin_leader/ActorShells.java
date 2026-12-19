import javassist.*;
/** Replace the rendering-heavy actor constructors only. Group construction and game actions stay original. */
public class ActorShells {
    public static void main(String[] args)throws Exception{
        String p="com.megacrit.cardcrawl.";
        ClassPool pool=new ClassPool(true);pool.insertClassPath(args[0]);pool.insertClassPath(args[1]);
        CtClass creature=pool.get(p+"core.AbstractCreature");
        for(CtConstructor c:creature.getDeclaredConstructors())c.setBody("{}");
        DisplayOnly.save(creature,args[1]);
        CtClass base=pool.get(p+"monsters.AbstractMonster");
        for(CtConstructor c:base.getDeclaredConstructors())c.setBody("{super();this.id=$2;this.powers=new java.util.ArrayList();}");
        DisplayOnly.save(base,args[1]);
        for(String id:new String[]{"GremlinThief","GremlinFat","GremlinWarrior","GremlinTsundere","GremlinWizard","GremlinLeader"}){
            boolean leader=id.equals("GremlinLeader");
            CtClass cls=pool.get(p+"monsters."+(leader?"city.":"exordium.")+id);
            for(CtConstructor c:cls.getDeclaredConstructors())
                c.setBody("{super(null,\""+id+"\",1,0f,0f,0f,0f,null,0f,0f);"+
                         (leader?"this.gremlins=new com.megacrit.cardcrawl.monsters.AbstractMonster[3];":"")+"}");
            DisplayOnly.save(cls,args[1]);
        }
        CtClass power=pool.get(p+"powers.AbstractPower");
        for(CtMethod m:power.getDeclaredMethods("loadRegion"))m.setBody("{}");
        DisplayOnly.save(power,args[1]);
    }
}
