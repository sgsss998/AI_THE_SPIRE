import javassist.*;
/** Suppress the statistics writer and power-image asset lookup; all death and card methods remain original. */
public class MuteRunStats{
    public static void main(String[] args)throws Exception{
        ClassPool cp=new ClassPool(true);cp.insertClassPath(args[0]);cp.insertClassPath(args[1]);
        CtClass c=cp.get("com.megacrit.cardcrawl.screens.stats.StatsScreen");
        c.getDeclaredMethod("incrementEnemySlain").setBody("{}");c.writeFile(args[1]);
        c=cp.get("com.megacrit.cardcrawl.powers.AbstractPower");
        c.getDeclaredMethod("loadRegion").setBody("{}");c.writeFile(args[1]);
    }
}
