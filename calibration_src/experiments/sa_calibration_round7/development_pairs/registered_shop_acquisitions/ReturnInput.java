package r7.shopacquisitions;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.input.InputHelper;
import com.megacrit.cardcrawl.rooms.ShopRoom;
import com.megacrit.cardcrawl.ui.buttons.CancelButton;
import java.nio.file.*;

@SpirePatch(clz=CancelButton.class,method="update")
public class ReturnInput {
    private static boolean delivered;
    public static void Prefix(CancelButton __instance) throws Exception {
        if (delivered || __instance.isHidden || AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.COMBAT_REWARD ||
            !(AbstractDungeon.getCurrRoom() instanceof ShopRoom)) return;
        Path root=Paths.get(System.getProperty("spire.r7.prism"));
        if (!Files.isRegularFile(root.resolve("press_escape"))) return;
        delivered=true;
        InputHelper.pressedEscape=true;
        Files.write(root.resolve("escape_delivered"),new byte[]{1});
    }
}
