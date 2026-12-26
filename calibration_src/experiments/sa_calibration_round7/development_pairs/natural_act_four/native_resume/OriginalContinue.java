package spire.resume;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.screens.mainMenu.MenuButton;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Paths;

@SpirePatch(clz=MenuButton.class,method="update")
public final class OriginalContinue {
    private static boolean pressed=false;
    public static void Postfix(MenuButton __instance) throws Exception {
        if(pressed || !Files.exists(Paths.get("saves/THE_SILENT.autosave")))return;
        Field mode=MenuButton.class.getDeclaredField("result");mode.setAccessible(true);
        if(mode.get(__instance)!=MenuButton.ClickResult.RESUME_GAME)return;
        pressed=true;
        Method original=MenuButton.class.getDeclaredMethod("resumeGame");
        original.setAccessible(true);original.invoke(__instance);
    }
}
