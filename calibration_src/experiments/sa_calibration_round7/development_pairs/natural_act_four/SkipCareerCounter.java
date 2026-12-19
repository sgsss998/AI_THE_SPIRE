import javassist.ClassPool;
import javassist.CtClass;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

/** The test has no profile. Isolate the career kill counter from combat damage. */
public class SkipCareerCounter {
    public static void main(String[] args) throws Exception {
        ClassPool pool=new ClassPool(true);
        pool.insertClassPath(args[0]);
        pool.insertClassPath(args[1]);
        CtClass stats=pool.get("com.megacrit.cardcrawl.screens.stats.StatsScreen");
        stats.getDeclaredMethod("incrementEnemySlain").setBody("{}");
        Path output=Paths.get(args[1],stats.getName().replace('.','/')+".class");
        Files.createDirectories(output.getParent());
        Files.write(output,stats.toBytecode());
    }
}
