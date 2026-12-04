import java.lang.reflect.*;
import java.util.*;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.map.MapRoomNode;
import com.megacrit.cardcrawl.relics.CoffeeDripper;
import com.megacrit.cardcrawl.rooms.*;
import com.megacrit.cardcrawl.ui.campfire.*;
import communicationmod.ChoiceScreenUtils;
import sun.misc.Unsafe;

/** Execute both the original relic's eligibility test and the installed bridge's actual choice list. */
public final class RetailChoices {
    public static void main(String[] args) throws Exception {
        Field m=Unsafe.class.getDeclaredField("theUnsafe");m.setAccessible(true);RetailBox.memory=(Unsafe)m.get(null);
        MapRoomNode node=RetailBox.shell(MapRoomNode.class);
        RestRoom room=RetailBox.shell(RestRoom.class);
        node.setRoom(room);AbstractDungeon.currMapNode=node;
        room.phase=AbstractRoom.RoomPhase.INCOMPLETE;room.campfireUI=RetailBox.shell(CampfireUI.class);
        Field field=CampfireUI.class.getDeclaredField("buttons");field.setAccessible(true);
        Method choices=ChoiceScreenUtils.class.getDeclaredMethod("getRestRoomChoices");choices.setAccessible(true);
        Method valid=ChoiceScreenUtils.class.getDeclaredMethod("getValidRestRoomButtons");valid.setAccessible(true);
        List<AbstractCampfireOption> buttons=new ArrayList<>();
        RestOption rest=RetailBox.shell(RestOption.class);
        SmithOption smith=RetailBox.shell(SmithOption.class);
        RecallOption recall=RetailBox.shell(RecallOption.class);
        Collections.addAll(buttons,rest,smith,recall);
        field.set(room.campfireUI,buttons);
        for(AbstractCampfireOption b:buttons)b.usable=true;
        if(!choices.invoke(null).equals(Arrays.asList("rest","smith","recall")))throw new AssertionError("Wrong ordinary choice list");
        RetailBox.set(RestOption.class,"TEXT",new String[10]);
        CoffeeDripper relic=RetailBox.shell(CoffeeDripper.class);
        for(AbstractCampfireOption b:buttons)if(!relic.canUseCampfireOption(b))b.usable=false;
        if(!choices.invoke(null).equals(Arrays.asList("smith","recall"))||((List)valid.invoke(null)).get(0)!=smith)
            throw new AssertionError("Original index 0 no longer points to Smith");
        System.out.println("ORIGINAL rest,smith,recall -> smith,recall");
    }
}
