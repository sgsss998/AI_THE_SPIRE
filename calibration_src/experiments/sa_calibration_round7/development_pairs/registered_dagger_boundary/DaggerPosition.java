package r7.registeredshapes;

import com.google.gson.JsonObject;
import com.megacrit.cardcrawl.core.AbstractCreature;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.monsters.beyond.Reptomancer;
import com.megacrit.cardcrawl.monsters.beyond.SnakeDagger;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.powers.MinionPower;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.List;
import java.util.IdentityHashMap;

public class DaggerPosition {
    static final String[] moves = {"INVALID", "STAB", "EXPLODE"};
    static final IdentityHashMap<AbstractMonster,Integer> ids = new IdentityHashMap<>();

    static Field field(Class<?> type, String name) throws Exception {
        Field f=type.getDeclaredField(name);
        f.setAccessible(true);
        return f;
    }
    static AbstractMonster monster(JsonObject row) throws Exception {
        int slot=row.get("storage_slot").getAsInt();
        AbstractMonster m;
        if(slot==2) m=new Reptomancer();
        else {
            int i=slot==4?0:slot==1?1:slot==3?2:3;
            float[] x=(float[])field(Reptomancer.class,"POSX").get(null);
            float[] y=(float[])field(Reptomancer.class,"POSY").get(null);
            m=new SnakeDagger(x[i],y[i]);
        }
        ids.put(m,ids.size());
        return m;
    }
    static byte move(String name){
        switch(name) {
            case "DAGGER_STAB": case "REPTOMANCER_SNAKE_STRIKE": return 1;
            case "DAGGER_EXPLODE": case "REPTOMANCER_SUMMON": return 2;
            case "REPTOMANCER_BIG_BITE": return 3;
            default: throw new IllegalArgumentException(name);
        }
    }
    static void restoreMove(AbstractMonster m,JsonObject data)throws Exception{
        if(m.currentHealth==0)return;
        Class<?> kind=m instanceof Reptomancer?Reptomancer.class:SnakeDagger.class;
        field(kind,"firstMove").setBoolean(m,false);
        String old=data.get("last_name").getAsString(), current=data.get("move_name").getAsString();
        m.moveHistory.clear();
        if(!old.equals("INVALID"))m.moveHistory.add(move(old));
        if(current.equals("REPTOMANCER_SUMMON")){
            Method f=AbstractMonster.class.getDeclaredMethod("setMove",byte.class,AbstractMonster.Intent.class);f.setAccessible(true);
            f.invoke(m,move(current),AbstractMonster.Intent.UNKNOWN);
        }else{
            Method f=AbstractMonster.class.getDeclaredMethod("setMove",byte.class,AbstractMonster.Intent.class,int.class);f.setAccessible(true);
            f.invoke(m,move(current),AbstractMonster.Intent.ATTACK,m.damage.get(current.equals("DAGGER_EXPLODE")?1:0).base);
        }
    }
    static void finish(JsonObject plan)throws Exception{
        List<AbstractMonster> a=AbstractDungeon.getCurrRoom().monsters.monsters;
        Reptomancer boss=(Reptomancer)a.get(3);
        AbstractMonster[] daggers=(AbstractMonster[])field(Reptomancer.class,"daggers").get(boss);
        daggers[0]=a.get(5); daggers[1]=a.get(1); daggers[2]=a.get(4); daggers[3]=a.get(0);
        AbstractDungeon.monsterHpRng=ShapesRoom.words(plan.getAsJsonArray("hp_rng"));
    }
    static int identity(AbstractMonster m) {
        if(!ids.containsKey(m))ids.put(m,ids.size());
        return ids.get(m);
    }
}
