package r7.mushroomselection;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.google.gson.*;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.helpers.*;
import com.megacrit.cardcrawl.helpers.input.InputHelper;
import com.megacrit.cardcrawl.neow.NeowRoom;
import com.megacrit.cardcrawl.monsters.MonsterGroup;
import com.megacrit.cardcrawl.monsters.exordium.FungiBeast;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.rooms.MonsterRoom;
import com.megacrit.cardcrawl.screens.select.HandCardSelectScreen;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;

/** Feed a private hover to the original handler; card classes, selection and movement remain retail. */
@SpirePatch(clz=NeowRoom.class,method="update")
public class SelectedDiscard {
    static boolean finished;
    static class Hover extends Hitbox {
        Hover() { super(8,8); }
        public void update() {}
    }
    static JsonArray ids(CardGroup group) {
        JsonArray result=new JsonArray();
        for (AbstractCard card:group.group) result.add(new JsonPrimitive(card.uuid.toString()));
        return result;
    }
    public static void Postfix(NeowRoom room) throws Exception {
        String path=System.getProperty("spire.r7.mushroom.undo");
        if(path==null||finished)return;
        finished=true;
        Path root=Paths.get(path);
        JsonObject result=new JsonObject();
        JsonArray output=new JsonArray();
        result.add("trials",output);
        try {
            AbstractPlayer player=AbstractDungeon.player;
            MonsterRoom combat=new MonsterRoom();
            AbstractDungeon.getCurrMapNode().setRoom(combat);
            combat.phase=AbstractRoom.RoomPhase.COMBAT;
            combat.monsters=new MonsterGroup(new FungiBeast(0,0));combat.monsters.init();
            Field hover=HandCardSelectScreen.class.getDeclaredField("hoveredCard");
            Field hitbox=AbstractCard.class.getDeclaredField("hb");
            Method select=HandCardSelectScreen.class.getDeclaredMethod("selectHoveredCard");
            Method undo=HandCardSelectScreen.class.getDeclaredMethod("updateSelectedCards");
            hover.setAccessible(true); hitbox.setAccessible(true); select.setAccessible(true); undo.setAccessible(true);
            JsonArray cases=new JsonParser().parse(new String(Files.readAllBytes(root.resolve("cards")),"UTF-8")).getAsJsonArray();
            for(JsonElement item:cases){
                JsonObject sample=item.getAsJsonObject();
                HandCardSelectScreen screen=AbstractDungeon.handCardSelectScreen;
                player.hand.clear();player.discardPile.clear();
                for(JsonElement entry:sample.getAsJsonArray("hand")){
                    JsonObject original=entry.getAsJsonObject();
                    AbstractCard card=CardLibrary.getCard(original.get("id").getAsString()).makeCopy();
                    card.uuid=UUID.fromString(original.get("uuid").getAsString());
                    for(int i=0;i<original.get("upgrades").getAsInt();i++)card.upgrade();
                    card.costForTurn=original.get("cost").getAsInt();
                    player.hand.group.add(card);
                }
                AbstractCard target=player.hand.group.get(sample.get("slot").getAsInt());
                screen.open("Discard",1,false,false);
                hover.set(screen,target);select.invoke(screen);
                JsonObject row=new JsonObject();row.addProperty("index",sample.get("index").getAsInt());row.addProperty("target",target.cardID);
                row.add("hand_before_undo",ids(player.hand));row.add("selected_before_undo",ids(screen.selectedCards));
                Object old=hitbox.get(target);boolean down=InputHelper.justClickedLeft;
                try{
                    Hover pointer=new Hover();pointer.hovered=true;hitbox.set(target,pointer);
                    target.current_x=target.target_x;target.current_y=target.target_y;
                    InputHelper.justClickedLeft=true;undo.invoke(screen);
                }finally{hitbox.set(target,old);InputHelper.justClickedLeft=down;}
                row.add("hand_after_undo",ids(player.hand));row.add("selected_after_undo",ids(screen.selectedCards));
                hover.set(screen,target);select.invoke(screen);
                row.add("hand_after_reselect",ids(player.hand));row.add("selected_after_reselect",ids(screen.selectedCards));
                output.add(row);
            }
            result.addProperty("status","settled");
        }catch(Throwable e){result.addProperty("status","failed");result.addProperty("error",e.toString());e.printStackTrace();}
        Files.write(root.resolve("result.tmp"),new Gson().toJson(result).getBytes("UTF-8"));
        Files.move(root.resolve("result.tmp"),root.resolve("result"),StandardCopyOption.REPLACE_EXISTING);
    }
}
