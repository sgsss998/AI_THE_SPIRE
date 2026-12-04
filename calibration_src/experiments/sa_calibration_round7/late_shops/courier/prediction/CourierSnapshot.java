package r7.couriertrace;
import com.badlogic.gdx.math.*;
import com.google.gson.Gson;
import com.megacrit.cardcrawl.cards.*;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import java.lang.reflect.*;
import java.util.*;

public final class CourierSnapshot {
    static int field(Class<?> cls,Object obj,String name)throws Exception {
        Field f=cls.getDeclaredField(name); f.setAccessible(true);return f.getInt(obj);
    }
    public static List<Object> seeded(com.megacrit.cardcrawl.random.Random r) {
        return Arrays.asList(Long.toUnsignedString(r.random.getState(0)),Long.toUnsignedString(r.random.getState(1)),r.counter);
    }
    public static Map<String,Object> capture(AbstractCard purchased)throws Exception {
        if(!(MathUtils.random instanceof RandomXS128))throw new IllegalStateException("Unknown global RNG");
        RandomXS128 global=(RandomXS128)MathUtils.random;
        Map<String,Object> out=new LinkedHashMap<>();
        out.put("seed",Long.toUnsignedString(Settings.seed));out.put("gold",AbstractDungeon.player.gold);
        out.put("floor",AbstractDungeon.floorNum);out.put("act",AbstractDungeon.actNum);out.put("ascension",AbstractDungeon.ascensionLevel);
        out.put("game_card_rng",seeded(AbstractDungeon.cardRng));out.put("merchant_rng",seeded(AbstractDungeon.merchantRng));
        out.put("global_rng",Arrays.asList(Long.toUnsignedString(global.getState(0)),Long.toUnsignedString(global.getState(1))));
        out.put("global_class",global.getClass().getName());out.put("bias",field(AbstractDungeon.class,null,"cardBlizzRandomizer"));
        AbstractRoom room=AbstractDungeon.getCurrRoom();out.put("room",room.getClass().getName());
        out.put("base_rare",field(AbstractRoom.class,room,"baseRareCardChance"));out.put("base_uncommon",field(AbstractRoom.class,room,"baseUncommonCardChance"));
        out.put("bought",Arrays.asList(purchased.cardID,purchased.type.name(),purchased.color.name(),purchased.price));
        List<String> rels=new ArrayList<>();for(AbstractRelic r:AbstractDungeon.player.relics)rels.add(r.relicId);out.put("relics",rels);
        Map<String,Object> pool=new LinkedHashMap<>();out.put("pool",pool);
        for(CardGroup group:new CardGroup[]{AbstractDungeon.commonCardPool,AbstractDungeon.uncommonCardPool,AbstractDungeon.rareCardPool}){
            List<Object> physical=new ArrayList<>();
            for(AbstractCard c:group.group)physical.add(Arrays.asList(c.cardID,c.type.name(),c.color.name()));
            pool.put(group.group.get(0).rarity.name(),physical);
        }
        return out;
    }
}
