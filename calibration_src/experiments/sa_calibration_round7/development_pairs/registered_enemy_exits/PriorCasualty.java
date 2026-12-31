package r7.registeredcurl;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import java.nio.file.*;
/** Preserve both original gone flags for an actor already dead when the room is reconstructed. */
@SpirePatch(clz=AbstractDungeon.class,method="update")
public class PriorCasualty {
    static boolean installed;
    public static void Prefix(AbstractDungeon dungeon) throws Exception {
        String path=System.getProperty("r7.curl");
        if(installed||path==null||!Files.isRegularFile(Paths.get(path,"ready")))return;
        if(AbstractDungeon.getCurrRoom()==null||AbstractDungeon.getCurrRoom().monsters==null)return;
        for(AbstractMonster m:AbstractDungeon.getCurrRoom().monsters.monsters){
            if(m.isDead && m.currentHealth==0){
                m.isDead=false;m.isDying=true;
                java.lang.reflect.Field timer=AbstractMonster.class.getDeclaredField("deathTimer");
                timer.setAccessible(true);timer.setFloat(m,-0.1f);
                java.lang.reflect.Method update=AbstractMonster.class.getDeclaredMethod("updateDeathAnimation");
                update.setAccessible(true);update.invoke(m);
                if(!m.isDead || !m.isDying || !m.powers.isEmpty())throw new IllegalStateException("Previous casualty did not finish fading");
            }
        }
        Files.write(Paths.get(path,"prior_stable"),new byte[]{1});installed=true;
    }
}
