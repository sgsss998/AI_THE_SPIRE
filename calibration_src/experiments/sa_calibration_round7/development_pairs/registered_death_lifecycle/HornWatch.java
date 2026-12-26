package r7.hornlife;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.AbstractGameAction;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.relics.GremlinHorn;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;

@SpirePatch(clz=GremlinHorn.class,method="onMonsterDeath")
public class HornWatch {
    private static void record(String phase,AbstractMonster monster) throws Exception {
        String root=System.getProperty("r7.curl");
        if(root==null || !Files.isRegularFile(Paths.get(root,"prior_stable")))return;
        JsonObject row=new JsonObject();
        row.addProperty("phase",phase);row.addProperty("enemy",monster.id);
        row.addProperty("slot",AbstractDungeon.getMonsters().monsters.indexOf(monster));
        row.addProperty("hp",monster.currentHealth);row.addProperty("energy",EnergyPanel.totalCount);
        row.addProperty("hand",AbstractDungeon.player.hand.size());row.addProperty("draw",AbstractDungeon.player.drawPile.size());
        JsonArray queue=new JsonArray();
        for(AbstractGameAction action:AbstractDungeon.actionManager.actions)queue.add(new JsonPrimitive(action.getClass().getSimpleName()));
        row.add("queue",queue);
        Files.write(Paths.get(root,"horn"),(row.toString()+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
    }
    public static void Prefix(GremlinHorn __instance, AbstractMonster m)throws Exception {record("before",m);}
    public static void Postfix(GremlinHorn __instance, AbstractMonster m)throws Exception {record("after",m);}
}
