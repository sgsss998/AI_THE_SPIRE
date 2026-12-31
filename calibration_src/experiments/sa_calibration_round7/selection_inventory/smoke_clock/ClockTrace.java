package r7.clocktrace;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.badlogic.gdx.Gdx;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;

/** Read-only calibration witness. No original code path or timer value is changed. */
public final class ClockTrace {
    private static void emit(String kind,AbstractPlayer p,String command) {
        if (!Boolean.getBoolean("spire.r7.readEscapeClock") || p==null) return;
        System.out.println("R7CLOCK\t"+kind+"\t"+Gdx.graphics.getFrameId()+"\t"+Float.floatToRawIntBits(p.escapeTimer)+"\t"+p.isEscaping+"\t"+command);
    }
    @SpirePatch(clz=AbstractPlayer.class,method="updateEscapeAnimation")
    public static class Clock {
        private static boolean pending;
        public static void Prefix(AbstractPlayer __instance) {
            pending=__instance.isEscaping;
            if(pending)emit("before_update",__instance,"-");
        }
        public static void Postfix(AbstractPlayer __instance) {
            if(pending)emit("after_update",__instance,"-");
        }
    }
    @SpirePatch(cls="communicationmod.CommandExecutor",method="executeCommand",paramtypez={String.class},requiredModId="CommunicationMod")
    public static class Command {
        public static void Prefix(String __0) {
            if(AbstractDungeon.player!=null && (AbstractDungeon.player.isEscaping || __0.startsWith("potion ")))
                emit("before_command",AbstractDungeon.player,__0);
        }
        public static void Postfix(String __0) {
            if(AbstractDungeon.player!=null && (AbstractDungeon.player.isEscaping || __0.startsWith("potion ")))
                emit("after_command",AbstractDungeon.player,__0);
        }
    }
}
