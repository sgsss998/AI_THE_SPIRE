package r7.angrydiscard;
import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.actions.*;
import com.megacrit.cardcrawl.actions.common.DiscardAction;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.helpers.input.InputHelper;
import com.megacrit.cardcrawl.monsters.*;
import com.megacrit.cardcrawl.monsters.exordium.*;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;

@SpirePatch(clz=NeowRoom.class,method="update")
public class LiveDiscard {
    static boolean done;
    static class Pointer extends Hitbox {
        Pointer(){super(8,8);}
        public void update(){}  // Only the hover position is injected.
    }
    static void field(Class<?> cl, Object target, String key, Object value)throws Exception {
        Field f=cl.getDeclaredField(key);f.setAccessible(true);f.set(target,value);
    }
    static void check(boolean ok){if(!ok)throw new AssertionError("Physical card selection differs");}
    static Method method(String name)throws Exception{
        Method m=HandCardSelectScreen.class.getDeclaredMethod(name);m.setAccessible(true);return m;
    }
    static void pick(HandCardSelectScreen s,AbstractCard c,Method click)throws Exception{
        field(HandCardSelectScreen.class,s,"hoveredCard",c);click.invoke(s);
    }
    static JsonArray indices(CardGroup g,List<AbstractCard> all){
        JsonArray arr=new JsonArray();for(AbstractCard c:g.group)arr.add(all.indexOf(c));return arr;
    }
    public static void Postfix(NeowRoom ignored)throws Exception{
        String path=System.getProperty("spire.r7.discard");if(path==null||done)return;done=true;
        Path dir=Paths.get(path);JsonObject out=new JsonObject();JsonArray rows=new JsonArray();out.add("rows",rows);
        try{
            JsonObject config=new JsonParser().parse(new String(Files.readAllBytes(dir.resolve("cards")),"UTF-8")).getAsJsonObject();
            AbstractPlayer p=AbstractDungeon.player;p.relics.clear();p.powers.clear();
            MonsterRoom room=new MonsterRoom();AbstractDungeon.getCurrMapNode().setRoom(room);room.phase=AbstractRoom.RoomPhase.COMBAT;
            room.monsters=new MonsterGroup(new GremlinFat(0,0));room.monsters.init();
            Method click=method("selectHoveredCard"),unselect=method("updateSelectedCards");
            for(int first=0;first<7;first++)for(int second=0;second<7;second++)if(first!=second){
                HandCardSelectScreen s=AbstractDungeon.handCardSelectScreen;List<AbstractCard> all=new ArrayList<>();
                p.hand.clear();p.discardPile.clear();p.drawPile.clear();
                for(JsonElement el:config.getAsJsonArray("cards")){
                    JsonArray x=el.getAsJsonArray();AbstractCard c=CardLibrary.getCard(x.get(0).getAsString()).makeCopy();
                    for(int n=0;n<x.get(1).getAsInt();n++)c.upgrade();
                    field(AbstractCard.class,c,"hb",new Pointer());p.hand.group.add(c);all.add(c);
                }
                s.open("Discard",2,false,false);pick(s,all.get(first),click);pick(s,all.get(second),click);
                check(s.selectedCards.size()==2&&s.selectedCards.group.get(0)==all.get(first)&&s.selectedCards.group.get(1)==all.get(second));
                AbstractCard extra=p.hand.group.get(0);pick(s,extra,click);check(p.hand.contains(extra)&&s.selectedCards.size()==2);
                for(int pass=0;pass<2;pass++){
                    AbstractCard target=pass==0?all.get(first):all.get(second);
                    for(AbstractCard c:s.selectedCards.group){c.current_x=c.target_x;c.current_y=c.target_y;c.hb.hovered=c==target;}
                    InputHelper.justClickedLeft=true;unselect.invoke(s);
                    check(!s.selectedCards.contains(target)&&s.selectedCards.size()==1&&p.hand.getTopCard()==target);
                    pick(s,target,click);
                }
                check(s.selectedCards.group.get(0)==all.get(first)&&s.selectedCards.group.get(1)==all.get(second));
                DiscardAction action=new DiscardAction(p,p,2,false);
                field(AbstractGameAction.class,action,"duration",-1f);s.wereCardsRetrieved=false;
                action.update();
                check(p.discardPile.size()==2&&p.discardPile.contains(all.get(first))&&p.discardPile.contains(all.get(second))&&s.wereCardsRetrieved);
                JsonObject record=new JsonObject();record.addProperty("first",first);record.addProperty("second",second);
                record.add("discard",indices(p.discardPile,all));record.add("hand",indices(p.hand,all));rows.add(record);
            }
            out.addProperty("status","settled");
        }catch(Throwable t){out.addProperty("status","failed");out.addProperty("error",t.toString());t.printStackTrace();}
        Files.write(dir.resolve("result.tmp"),new Gson().toJson(out).getBytes("UTF-8"));
        Files.move(dir.resolve("result.tmp"),dir.resolve("result"),StandardCopyOption.REPLACE_EXISTING);
    }
}
