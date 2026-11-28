import com.megacrit.cardcrawl.core.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.rooms.ShopRoom;
import com.megacrit.cardcrawl.shop.Merchant;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.screens.CombatRewardScreen;
import com.megacrit.cardcrawl.ui.buttons.*;
import com.megacrit.cardcrawl.ui.panels.*;
import com.megacrit.cardcrawl.characters.TheSilent;
import com.megacrit.cardcrawl.helpers.ModHelper;
import java.lang.reflect.*;
import java.util.*;
import sun.misc.Unsafe;

public class RetailReturn {
    static class QuietCancel extends CancelButton { public void hide(){} public void hideInstantly(){} }
    static class QuietProceed extends ProceedButton { public void show(){} public void hide(){} }
    static class QuietBanner extends DynamicBanner { public void hide(){} }
    public static void main(String[] args) throws Exception {
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        ShopRoom room=RetailBox.shell(ShopRoom.class);Merchant merchant=RetailBox.shell(Merchant.class);
        room.setMerchant(merchant);MapRoomNode node=RetailBox.shell(MapRoomNode.class);AbstractDungeon.currMapNode=node;
        Field rf=MapRoomNode.class.getDeclaredField("room");rf.setAccessible(true);rf.set(node,room);
        AbstractDungeon.player=RetailBox.shell(TheSilent.class);AbstractDungeon.player.relics=new ArrayList<>();
        AbstractDungeon.dynamicBanner=RetailBox.shell(QuietBanner.class);AbstractDungeon.overlayMenu=RetailBox.shell(OverlayMenu.class);
        AbstractDungeon.overlayMenu.cancelButton=RetailBox.shell(QuietCancel.class);AbstractDungeon.overlayMenu.proceedButton=RetailBox.shell(QuietProceed.class);
        AbstractDungeon.combatRewardScreen=RetailBox.shell(CombatRewardScreen.class);AbstractDungeon.combatRewardScreen.rewards=new ArrayList<>();
        AbstractDungeon.previousScreen=null;AbstractDungeon.screen=AbstractDungeon.CurrentScreen.COMBAT_REWARD;AbstractDungeon.isScreenUp=true;
        AbstractDungeon.closeCurrentScreen();
        System.out.println("RETURN\t"+AbstractDungeon.screen+"\t"+AbstractDungeon.isScreenUp+"\t"+(AbstractDungeon.getCurrRoom()==room));
    }
}
