package spire.physicalclick;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.evacipated.cardcrawl.modthespire.lib.SpireReturn;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardQueueItem;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;

@SpirePatch(cls="communicationmod.CommandExecutor",method="executePlayCommand")
public final class ClickTarget {
    public static SpireReturn<Void> Prefix(String[] tokens) throws Exception {
        AbstractPlayer hero=AbstractDungeon.player;
        if(hero==null || !hero.hasPower("Surrounded") || tokens.length!=3) return SpireReturn.Continue();
        ArrayList<AbstractMonster> team=AbstractDungeon.getCurrRoom().monsters.monsters;
        if(team.size()!=2 || !team.get(0).id.equals("SpireShield") || !team.get(1).id.equals("SpireSpear")) throw new IllegalStateException("Unexpected pincer");
        int place=Integer.parseInt(tokens[1])-1, slot=Integer.parseInt(tokens[2]);
        AbstractCard card=hero.hand.group.get(place);AbstractMonster actor=team.get(slot);
        if(actor.isDeadOrEscaped() || !card.canUse(hero, actor) || (card.target!=AbstractCard.CardTarget.ENEMY && card.target!=AbstractCard.CardTarget.SELF_AND_ENEMY)) throw new IllegalArgumentException("Unavailable real card target");
        Field hoveredCard=AbstractPlayer.class.getDeclaredField("hoveredCard"), hoveredMonster=AbstractPlayer.class.getDeclaredField("hoveredMonster");
        hoveredCard.setAccessible(true);hoveredMonster.setAccessible(true);
        hoveredCard.set(hero,card);hoveredMonster.set(hero,actor);
        Method play=AbstractPlayer.class.getDeclaredMethod("playCard");play.setAccessible(true);
        Method back=AbstractMonster.class.getDeclaredMethod("applyBackAttack");back.setAccessible(true);
        boolean prior=hero.flipHorizontal;
        int old=AbstractDungeon.actionManager.cardQueue.size();
        play.invoke(hero);
        ArrayList<CardQueueItem> queue=AbstractDungeon.actionManager.cardQueue;
        if(queue.size()!=old+1 || queue.get(old).card!=card || queue.get(old).monster!=actor || hero.flipHorizontal!=(actor.drawX<hero.drawX)) throw new IllegalStateException("Official play path did not bind card, actor and facing");
        String row=String.join("\t",card.cardID,Integer.toString(place),actor.id,Boolean.toString(prior),Boolean.toString(hero.flipHorizontal),back.invoke(team.get(0)).toString(),back.invoke(team.get(1)).toString());
        Files.write(Paths.get(System.getProperty("r7.click.audit")),(row+"\n").getBytes(StandardCharsets.UTF_8),StandardOpenOption.CREATE,StandardOpenOption.APPEND);
        return SpireReturn.Return(null);
    }
}
