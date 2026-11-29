package r7.secondleader;
import java.nio.file.*;
import com.google.gson.*;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.*;

@SpirePatch(clz=AbstractDungeon.class,method="update")
public class NativeMenu {
    public static void Postfix(AbstractDungeon dungeon)throws Exception {
        if(!NaturalHand.done || FixtureLeader.config==null || AbstractDungeon.getCurrRoom()==null ||
           AbstractDungeon.getCurrRoom().monsters==null || AbstractDungeon.getCurrRoom().monsters.monsters.size()!=9)return;
        AbstractPlayer p=AbstractDungeon.player;MonsterGroup group=AbstractDungeon.getCurrRoom().monsters;
        JsonObject result=new JsonObject();JsonArray rights=new JsonArray(),hand=new JsonArray();
        for(int i=0;i<p.hand.group.size();i++) {
            AbstractCard c=p.hand.group.get(i);hand.add(c.uuid.toString());
            if(c.target==AbstractCard.CardTarget.ENEMY || c.target==AbstractCard.CardTarget.SELF_AND_ENEMY) {
                for(int j=0;j<group.monsters.size();j++) {
                    AbstractMonster m=group.monsters.get(j);
                    if(!m.isDeadOrEscaped()&&!m.halfDead&&c.canUse(p,m))rights.add("play "+(i+1)+" "+j);
                }
            } else if(c.canUse(p,null)) rights.add("play "+(i+1));
        }
        result.add("hand_uuids",hand);result.add("play",rights);
        Path base=FixtureLeader.config,temp=base.resolveSibling("native-menu-tmp");Files.write(temp,result.toString().getBytes("UTF-8"));
        Files.move(temp,base.resolveSibling("native-menu"),StandardCopyOption.REPLACE_EXISTING);
    }
}
