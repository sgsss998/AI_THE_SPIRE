package r7.registeredshapes;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.core.AbstractCreature;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.cards.DamageInfo;
import com.google.gson.JsonObject;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
public class Barrier {
    static void log(AbstractCreature m,String phase,int amount)throws Exception{
        String where=System.getProperty("r7.curl");
        if(where==null || !(m instanceof AbstractMonster) || !Files.exists(Paths.get(where,"prior_stable")))return;
        AbstractMonster actor=(AbstractMonster)m;JsonObject a=new JsonObject();
        a.addProperty("stage",phase);a.addProperty("slot",AbstractDungeon.getMonsters().monsters.indexOf(actor));
        a.addProperty("amount",amount);a.addProperty("hp",m.currentHealth);a.addProperty("block",m.currentBlock);
        a.addProperty("dying",actor.isDying);a.addProperty("dead",actor.isDead);
        a.addProperty("curl",actor.hasPower("Curl Up")?actor.getPower("Curl Up").amount:0);
        Files.write(Paths.get(where,"barrier"),(a.toString()+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    @SpirePatch(clz=AbstractCreature.class,method="addBlock")
    public static class Block{
        public static void Prefix(AbstractCreature __instance,int blockAmount)throws Exception{log(__instance,"before_add",blockAmount);}
        public static void Postfix(AbstractCreature __instance,int blockAmount)throws Exception{log(__instance,"after_add",blockAmount);}
    }
    @SpirePatch(clz=AbstractMonster.class,method="damage")
    public static class Damage{
        public static void Prefix(AbstractMonster __instance,DamageInfo info)throws Exception{log(__instance,"before_damage",info.output);}
        public static void Postfix(AbstractMonster __instance,DamageInfo info)throws Exception{log(__instance,"after_damage",info.output);}
    }
}
