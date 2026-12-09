package spire.calibration;

import com.evacipated.cardcrawl.modthespire.lib.SpirePatch;
import com.evacipated.cardcrawl.modthespire.lib.SpirePostfixPatch;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.characters.AbstractPlayer;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.potions.AbstractPotion;
import com.megacrit.cardcrawl.potions.PotionSlot;
import com.megacrit.cardcrawl.powers.AbstractPower;
import com.megacrit.cardcrawl.relics.AbstractRelic;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Add read-only control primitives to the existing paired original capture. */
@SpirePatch(cls = "oracle.NativeGameOracle", method = "publicUi")
public class NativeVisibleMenu {
    @SpirePostfixPatch
    public static Map<String, Object> Postfix(Map<String, Object> __result) {
        if (AbstractDungeon.player == null || AbstractDungeon.currMapNode == null) {
            return __result;
        }
        Map<String, Object> controls = new LinkedHashMap<>();
        try {
            if (AbstractDungeon.screen == AbstractDungeon.CurrentScreen.COMBAT_REWARD
                    || "REST".equals(String.valueOf(__result.get("kind")))
                    || "SHOP_ROOM".equals(String.valueOf(__result.get("kind")))) {
                Object button = AbstractDungeon.overlayMenu.proceedButton;
                Field hidden = button.getClass().getDeclaredField("isHidden");
                hidden.setAccessible(true);
                if (AbstractDungeon.screen == AbstractDungeon.CurrentScreen.COMBAT_REWARD) {
                    controls.put("reward_proceed_hidden", hidden.getBoolean(button));
                } else if ("SHOP_ROOM".equals(String.valueOf(__result.get("kind")))) {
                    controls.put("shop_proceed_hidden", hidden.getBoolean(button));
                } else {
                    controls.put("campfire_proceed_hidden", hidden.getBoolean(button));
                }
            }
            if (AbstractDungeon.screen == AbstractDungeon.CurrentScreen.SHOP) {
                controls.put("shop_leave_hidden", AbstractDungeon.overlayMenu.cancelButton.isHidden);
            }
            if (AbstractDungeon.screen == AbstractDungeon.CurrentScreen.GRID
                    && AbstractDungeon.gridSelectScreen.confirmScreenUp
                    && AbstractDungeon.gridSelectScreen.forUpgrade) {
                controls.put("upgrade_preview_cancel_hidden", AbstractDungeon.overlayMenu.cancelButton.isHidden);
            }
            List<Object> belt = new ArrayList<>();
            boolean ordinaryCombat = !AbstractDungeon.isScreenUp
                    && AbstractDungeon.screen == AbstractDungeon.CurrentScreen.NONE
                    && AbstractDungeon.getCurrRoom().phase == AbstractRoom.RoomPhase.COMBAT
                    && !AbstractDungeon.actionManager.turnHasEnded
                    && "WAITING_ON_USER".equals(String.valueOf(AbstractDungeon.actionManager.phase));
            for (AbstractPotion potion : AbstractDungeon.player.potions) {
                if (potion instanceof PotionSlot) {
                    continue;
                }
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("slot", potion.slot);
                item.put("id", potion.ID);
                item.put("obtained", potion.isObtained);
                item.put("target_required", potion.targetRequired);
                // Only the reviewed base implementations are read here. An override
                // needs a separate purity and behavior check before being called.
                if (potion.getClass().getMethod("canUse").getDeclaringClass() == AbstractPotion.class) {
                    boolean canUse = potion.canUse();
                    item.put("base_can_use", canUse);
                    if (canUse && potion.targetRequired && ordinaryCombat && supportedTargetedPotion(potion.ID)) {
                        List<Integer> slots = potionTargets();
                        if (slots != null) {
                            item.put("target_slots", slots);
                        }
                    }
                }
                if (potion.getClass().getMethod("canDiscard").getDeclaringClass() == AbstractPotion.class) {
                    item.put("base_can_discard", potion.canDiscard());
                }
                belt.add(item);
            }
            controls.put("belt", belt);
            if (AbstractDungeon.screen == AbstractDungeon.CurrentScreen.HAND_SELECT) {
                controls.put("remaining_hand_hitboxes", cardHitboxes(AbstractDungeon.player.hand.group));
                controls.put("selected_hand_hitboxes", cardHitboxes(AbstractDungeon.handCardSelectScreen.selectedCards.group));
            }
            if (AbstractDungeon.getCurrRoom().phase == AbstractRoom.RoomPhase.COMBAT) {
                List<Object> draw = new ArrayList<>();
                for (AbstractCard card : AbstractDungeon.player.drawPile.group) {
                    Map<String, Object> item = new LinkedHashMap<>();
                    item.put("id", card.cardID);
                    item.put("uuid", card.uuid.toString());
                    item.put("upgrades", card.timesUpgraded);
                    draw.add(item);
                }
                controls.put("draw_pile_bottom_to_top", draw);
            }
            if (ordinaryCombat) {
                controls.put("card_eligibility", cardEligibility(AbstractDungeon.player));
                controls.put("end_turn", endTurn(AbstractDungeon.player));
            }
        } catch (ReflectiveOperationException | RuntimeException error) {
            controls.put("error", error.getClass().getSimpleName());
        }
        __result.put("visible_controls_v1", controls);
        return __result;
    }

    private static List<Object> cardHitboxes(List<AbstractCard> cards) {
        List<Object> result = new ArrayList<>();
        for (AbstractCard card : cards) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("uuid", card.uuid.toString());
            item.put("x", Math.round(card.hb.cX / Settings.scale));
            item.put("y", Math.round((Settings.HEIGHT - card.hb.cY) / Settings.scale));
            result.add(item);
        }
        return result;
    }

    private static Map<String, Boolean> endTurn(AbstractPlayer player) throws ReflectiveOperationException {
        Object button = AbstractDungeon.overlayMenu.endTurnButton;
        Field enabled = button.getClass().getDeclaredField("enabled");
        Field disabled = button.getClass().getDeclaredField("isDisabled");
        enabled.setAccessible(true);
        disabled.setAccessible(true);
        Map<String, Boolean> status = new LinkedHashMap<>();
        status.put("enabled", enabled.getBoolean(button));
        status.put("cached_disabled", disabled.getBoolean(button));
        status.put("dragging_card", player.isDraggingCard);
        status.put("targeting_card", player.inSingleTargetMode);
        return status;
    }

    private static boolean supportedTargetedPotion(String id) {
        return "FearPotion".equals(id) || "Weak Potion".equals(id)
                || "Fire Potion".equals(id) || "Poison Potion".equals(id);
    }

    private static List<Integer> potionTargets() {
        List<AbstractMonster> monsters = AbstractDungeon.getMonsters().monsters;
        List<Integer> slots = new ArrayList<>();
        for (int index = 0; index < monsters.size(); index++) {
            AbstractMonster monster = monsters.get(index);
            if (monster.halfDead || monster.isEscaping || monster.escaped) {
                return null;
            }
            if (!monster.isDying && !monster.isDead && monster.currentHealth > 0) {
                slots.add(index);
            }
        }
        return slots;
    }

    private static List<Object> cardEligibility(AbstractPlayer player) throws ReflectiveOperationException {
        List<Object> result = new ArrayList<>();
        if (!player.blights.isEmpty()) {
            return result;
        }
        for (AbstractPower power : player.powers) {
            if (power.getClass().getMethod("canPlayCard", AbstractCard.class).getDeclaringClass() != AbstractPower.class) {
                return result;
            }
        }
        for (AbstractRelic relic : player.relics) {
            if (relic.getClass().getMethod("canPlay", AbstractCard.class).getDeclaringClass() != AbstractRelic.class) {
                return result;
            }
        }
        for (AbstractCard other : player.hand.group) {
            if (other.getClass().getMethod("canPlay", AbstractCard.class).getDeclaringClass() != AbstractCard.class) {
                return result;
            }
        }
        for (int slot = 0; slot < player.hand.group.size(); slot++) {
            AbstractCard card = player.hand.group.get(slot);
            Class<?> type = card.getClass();
            if (!type.getName().startsWith("com.megacrit.cardcrawl.cards.")
                    || type.getMethod("canUse", AbstractPlayer.class, AbstractMonster.class).getDeclaringClass() != AbstractCard.class
                    || type.getMethod("cardPlayable", AbstractMonster.class).getDeclaringClass() != AbstractCard.class
                    || type.getMethod("hasEnoughEnergy").getDeclaringClass() != AbstractCard.class
                    || type.getMethod("freeToPlay").getDeclaringClass() != AbstractCard.class) {
                continue;
            }
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("slot", slot);
            item.put("id", card.cardID);
            item.put("uuid", card.uuid.toString());
            List<Integer> targets = new ArrayList<>();
            // These base guards write only the transient failure tooltip.
            // Keep the real held instance and restore that value before returning.
            String message = card.cantUseMessage;
            try {
                switch (card.target) {
                    case ENEMY:
                    case SELF_AND_ENEMY:
                        List<AbstractMonster> monsters = AbstractDungeon.getMonsters().monsters;
                        for (int index = 0; index < monsters.size(); index++) {
                            AbstractMonster target = monsters.get(index);
                            if (target.currentHealth > 0 && !target.isDead && !target.isDying && !target.isEscaping
                                    && !target.escaped && !target.halfDead && card.canUse(player, target)) {
                                targets.add(index);
                            }
                        }
                        break;
                    case SELF:
                    case ALL:
                    case ALL_ENEMY:
                    case NONE:
                        if (card.canUse(player, null)) {
                            targets.add(null);
                        }
                        break;
                    default:
                        continue;
                }
            } finally {
                card.cantUseMessage = message;
            }
            item.put("playable_targets", targets);
            result.add(item);
        }
        return result;
    }
}
