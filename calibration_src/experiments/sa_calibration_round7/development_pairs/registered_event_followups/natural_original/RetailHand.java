package r7.fishhand;

import com.evacipated.cardcrawl.modthespire.lib.*;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.Hitbox;
import com.megacrit.cardcrawl.helpers.input.InputHelper;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;
import java.lang.reflect.*;
import java.util.*;

/** Address the original private hand handlers with the UUID from the live decision. */
public class RetailHand {
    static class LocalHover extends Hitbox {
        LocalHover(){super(8,8);}
        public void update(){}
    }
    static boolean available(){
        if(AbstractDungeon.screen!=AbstractDungeon.CurrentScreen.HAND_SELECT || !AbstractDungeon.isScreenUp)return false;
        HandCardSelectScreen s=AbstractDungeon.handCardSelectScreen;
        return s!=null && s.selectedCards.size()==1 && s.numCardsToSelect==1 && !s.wereCardsRetrieved;
    }
    @SpirePatch(cls="communicationmod.CommandExecutor",method="getAvailableCommands",paramtypez={})
    public static class Advertise{
        @SpirePostfixPatch public static ArrayList<String> Postfix(ArrayList<String> __result){
            if(!available())return __result;
            ArrayList<String> out=new ArrayList<String>(__result);out.add("r7hand");return out;
        }
    }
    @SpirePatch(cls="communicationmod.CommandExecutor",method="executeCommand",paramtypez={String.class})
    public static class Execute{
        @SpirePrefixPatch public static SpireReturn<Boolean> Prefix(String __0)throws Exception{
            if(__0==null||!__0.startsWith("r7hand "))return SpireReturn.Continue();
            if(!available())throw new IllegalStateException("No single selected card");
            String[] a=__0.split(" ");
            if(a.length!=4||!a[2].matches("[0-9]"))throw new IllegalArgumentException("Expected operation, slot and UUID");
            boolean select=a[1].equals("replace");
            if(!select&&!a[1].equals("undo"))throw new IllegalArgumentException("Unknown hand operation");
            HandCardSelectScreen s=AbstractDungeon.handCardSelectScreen;
            AbstractCard card=(select?AbstractDungeon.player.hand:s.selectedCards).group.get(Integer.parseInt(a[2]));
            if(!card.uuid.equals(UUID.fromString(a[3])))throw new IllegalArgumentException("Stale card UUID");
            if(select){
                Field hovered=s.getClass().getDeclaredField("hoveredCard");hovered.setAccessible(true);
                hovered.set(s,card);
                Method click=s.getClass().getDeclaredMethod("selectHoveredCard");click.setAccessible(true);click.invoke(s);
            }else{
                Field hitbox=AbstractCard.class.getDeclaredField("hb");hitbox.setAccessible(true);Object prior=hitbox.get(card);
                boolean held=InputHelper.justClickedLeft;
                try{
                    LocalHover pointer=new LocalHover();pointer.hovered=true;hitbox.set(card,pointer);
                    card.current_x=card.target_x;card.current_y=card.target_y;InputHelper.justClickedLeft=true;
                    Method click=s.getClass().getDeclaredMethod("updateSelectedCards");click.setAccessible(true);click.invoke(s);
                }finally{hitbox.set(card,prior);InputHelper.justClickedLeft=held;}
            }
            // Deselection can leave the same screen and queue intact. Notify the
            // normal original transport that it should publish its new boundary.
            communicationmod.GameStateListener.registerStateChange();
            return SpireReturn.Return(true);
        }
    }
}
