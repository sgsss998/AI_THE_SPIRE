package r7.awakened;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.helpers.Hitbox;
import com.megacrit.cardcrawl.helpers.input.InputHelper;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;
import java.lang.reflect.*;
import java.nio.file.*;

/** Direct the original selection handler to the same card as a pointer in this isolated windowless process. */
@SpirePatch(clz=HandCardSelectScreen.class,method="update")
public class PickerClick {
    static class Pointer extends Hitbox {
        Pointer(){super(8,8);}
        public void update(){} // Original code reads the stable hovered state from this local pointer.
    }
    public static void Prefix(HandCardSelectScreen s)throws Exception{
        String base=System.getProperty("spire.r7.picker");if(base==null)return;
        Path intent=Paths.get(base,"pick");
        if(!Files.exists(intent))return;
        String[] op=new String(Files.readAllBytes(intent),"UTF-8").split(" ");
        Files.delete(intent);
        if(s.selectedCards.size()!=1)throw new IllegalStateException("Need one previously selected card");
        if(op[0].equals("replace")){
            AbstractCard target=AbstractDungeon.player.hand.group.get(Integer.parseInt(op[1]));
            Field hover=s.getClass().getDeclaredField("hoveredCard");hover.setAccessible(true);hover.set(s,target);
            Method click=s.getClass().getDeclaredMethod("selectHoveredCard");click.setAccessible(true);click.invoke(s);
        }else if(op[0].equals("undo")){
            AbstractCard target=s.selectedCards.getTopCard();
            Field hb=AbstractCard.class.getDeclaredField("hb");hb.setAccessible(true);
            Object prior=hb.get(target);Pointer pointer=new Pointer();pointer.hovered=true;
            hb.set(target,pointer);boolean old=InputHelper.justClickedLeft;
            try{
                target.current_x=target.target_x;target.current_y=target.target_y;
                InputHelper.justClickedLeft=true;
                Method click=s.getClass().getDeclaredMethod("updateSelectedCards");click.setAccessible(true);click.invoke(s);
            }finally{hb.set(target,prior);InputHelper.justClickedLeft=old;}
        }else throw new IllegalArgumentException(op[0]);
    }
}
