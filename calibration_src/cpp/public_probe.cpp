// Read-only, same-call metadata for the pinned Env OBS4. No policy admission.
#include <algorithm>
#include <array>
#include <stdexcept>
#include <string>
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

namespace py = pybind11;
using namespace sts;
using namespace sts::env;

namespace {

bool multiTask(CardSelectTask t) {
    return t == CardSelectTask::EXHAUST_MANY || t == CardSelectTask::GAMBLE ||
           t == CardSelectTask::DISCARD || t == CardSelectTask::RETAIN ||
           t == CardSelectTask::SCRY || t == CardSelectTask::MEDITATE ||
           t == CardSelectTask::FORETHOUGHT_MANY;
}

void bounded(int count, int capacity, const char *field) {
    if (count < 0 || count > capacity)
        throw py::value_error(std::string("probe capacity rejection: ") + field +
                              " actual=" + std::to_string(count) + " capacity=" + std::to_string(capacity));
}

py::dict cardIdentity(CardId id) {
    const int n = static_cast<int>(id);
    if (n <= 0 || n >= static_cast<int>(std::size(cardStringIds)))
        throw py::value_error("probe encountered invalid card ID in a populated visible slot");
    py::dict d;
    d["enum_id"] = n;
    d["observation_id"] = n + 1;
    d["native_id"] = cardStringIds[n];
    return d;
}

py::dict visibleCard(const CardInstance &c, int slot) {
    py::dict d = cardIdentity(c.id);
    d["slot"] = slot;
    d["upgraded"] = c.upgraded;
    d["cost"] = static_cast<int>(c.cost);
    d["cost_for_turn"] = static_cast<int>(c.costForTurn);
    d["special_data"] = static_cast<int>(c.specialData);
    d["free_once"] = c.freeToPlayOnce;
    d["retain"] = c.retain;
    d["requires_target"] = c.requiresTarget();
    return d;
}

int combatChoiceCount(const Env &e) {
    const auto &b = e.bc;
    if (b.inputState != InputState::CARD_SELECT) return 0;
    switch (b.cardSelectInfo.cardSelectTask) {
        case CardSelectTask::CODEX: return 4;
        case CardSelectTask::DISCOVERY: return 3 + b.cardSelectInfo.discovery_CanSkip();
        case CardSelectTask::FOREIGN_INFLUENCE: return 4;
        case CardSelectTask::EXHUME: return static_cast<int>(b.cards.exhaustPile.size());
        case CardSelectTask::HEADBUTT:
        case CardSelectTask::HOLOGRAM:
        case CardSelectTask::LIQUID_MEMORIES_POTION:
        case CardSelectTask::MEDITATE: return static_cast<int>(b.cards.discardPile.size());
        case CardSelectTask::SEEK:
        case CardSelectTask::OMNISCIENCE: return static_cast<int>(b.cards.drawPile.size());
        case CardSelectTask::SECRET_TECHNIQUE:
        case CardSelectTask::SECRET_WEAPON: {
            const auto type = b.cardSelectInfo.cardSelectTask == CardSelectTask::SECRET_TECHNIQUE ? CardType::SKILL : CardType::ATTACK;
            int count = 0;
            for (const auto &c : b.cards.drawPile) count += c.getType() == type;
            return count;  // Only aggregate size of the currently displayed grid.
        }
        case CardSelectTask::SCRY:
            bounded(b.cardSelectInfo.data0, static_cast<int>(b.cards.drawPile.size()), "SCRY displayed range");
            return b.cardSelectInfo.data0;
        case CardSelectTask::WISH: return 3;
        case CardSelectTask::STANCE_CHOICE: return 2;
        case CardSelectTask::ARMAMENTS:
        case CardSelectTask::DUAL_WIELD:
        case CardSelectTask::EXHAUST_ONE:
        case CardSelectTask::EXHAUST_MANY:
        case CardSelectTask::FORETHOUGHT:
        case CardSelectTask::GAMBLE:
        case CardSelectTask::NIGHTMARE:
        case CardSelectTask::RECYCLE:
        case CardSelectTask::SETUP:
        case CardSelectTask::WARCRY:
        case CardSelectTask::DISCARD:
        case CardSelectTask::RETAIN:
        case CardSelectTask::FORETHOUGHT_MANY: return b.cards.cardsInHand;
        default: throw py::value_error("unreviewed combat choice task; no default-hand inference");
    }
}

int choiceDomain(const Env &e) {
    if (e.inBattle) return combatChoiceCount(e);
    // Env.choiceCount uses a 16-slot domain even for NEOW's four descriptions.
    return e.choiceCount();
}

py::dict choiceSource(const Env &e, int slot) {
    py::dict d;
    d["public_slot"] = slot;
    d["base_offset"] = OBS_CHOICES + slot * CHOICE_W;
    d["definition"] = "Env::observe/choice block";
    if (e.inBattle) {
        switch (e.bc.cardSelectInfo.cardSelectTask) {
            case CardSelectTask::SEEK:
            case CardSelectTask::SECRET_TECHNIQUE:
            case CardSelectTask::SECRET_WEAPON:
            case CardSelectTask::OMNISCIENCE: d["container"] = "displayed_draw_grid"; break;
            case CardSelectTask::SCRY: d["container"] = "displayed_scry_grid"; break;
            case CardSelectTask::EXHUME: d["container"] = "bc.cards.exhaustPile"; break;
            case CardSelectTask::HEADBUTT:
            case CardSelectTask::HOLOGRAM:
            case CardSelectTask::LIQUID_MEMORIES_POTION:
            case CardSelectTask::MEDITATE: d["container"] = "bc.cards.discardPile"; break;
            case CardSelectTask::CODEX:
            case CardSelectTask::DISCOVERY:
            case CardSelectTask::FOREIGN_INFLUENCE: d["container"] = slot < 3 ? "displayed_card_offers" : "displayed_skip"; break;
            case CardSelectTask::WISH:
            case CardSelectTask::STANCE_CHOICE: d["container"] = "displayed_task_options"; break;
            default: d["container"] = "bc.cards.hand"; break; // task validated above
        }
    } else {
        switch (e.gc.screenState) {
            case ScreenState::CARD_SELECT: d["container"] = "gc.info.toSelectCards.public_grid"; break;
            case ScreenState::REWARDS: d["container"] = "displayed_reward_actions"; break;
            case ScreenState::SHOP_ROOM: d["container"] = "displayed_shop_slots"; break;
            case ScreenState::BOSS_RELIC_REWARDS: d["container"] = "displayed_boss_relic_options"; break;
            case ScreenState::EVENT_SCREEN:
                d["container"] = e.gc.curEvent == Event::MATCH_AND_KEEP ? "Env.matchSeen.public_grid" : "displayed_event_options";
                break;
            case ScreenState::MAP_SCREEN: d["container"] = "displayed_map_options"; break;
            case ScreenState::REST_ROOM: d["container"] = "displayed_rest_options"; break;
            case ScreenState::TREASURE_ROOM: d["container"] = "displayed_treasure_options"; break;
            default: d["container"] = "unclassified_screen"; break;
        }
    }
    return d; // Never includes internal draw index, UUID, or per-instance ID.
}

py::dict inspectEnv(const Env &e) {
    static_assert(OBS_VERSION == 4 && OBS_SIZE == 1761 && N_ACTIONS == 146,
                  "public probe requires reviewed OBS4 layout");
    if (!e.gc.map) throw py::value_error("inspect_env requires reset before observation");
    if (e.leakControl != 0) throw py::value_error("hidden-state negative-control mode is forbidden");
    const auto stepBefore = e.steps;
    const bool battle = e.inBattle;
    // Validate before observe: its grid helpers have 64-element scratch arrays.
    const int hand = battle ? e.bc.cards.cardsInHand : 0;
    const int draw = battle ? static_cast<int>(e.bc.cards.drawPile.size()) : 0;
    const int discard = battle ? static_cast<int>(e.bc.cards.discardPile.size()) : 0;
    const int exhaust = battle ? static_cast<int>(e.bc.cards.exhaustPile.size()) : 0;
    const int monsters = battle ? e.bc.monsters.monsterCount : 0;
    const int gameCount = battle ? e.bc.monsters.gameCount : 0;
    const int potions = battle ? e.bc.potionCapacity : e.gc.potionCapacity;
    const int deck = e.gc.deck.size();
    const int relics = e.gc.relics.size();
    bounded(hand, 10, "hand"); bounded(draw, MAX_PILE, "draw");
    bounded(discard, MAX_PILE, "discard"); bounded(exhaust, MAX_PILE, "exhaust");
    bounded(deck, Deck::MAX_SIZE, "master deck"); bounded(monsters, 5, "monsters");
    bounded(gameCount, MonsterGroup::MAX_GAME_LIST, "complete monster game list");
    bounded(potions, 5, "potions"); bounded(e.multiSel.size(), 10, "multi-selected");
    const int domain = choiceDomain(e);
    bounded(domain, N_CHOICES, "choice slot domain");

    py::array_t<float> base(OBS_SIZE);
    py::array_t<std::uint8_t> mask(N_ACTIONS);
    e.observe(base.mutable_data());
    e.mask(mask.mutable_data());

    py::dict result, frame, counts, capacities, selection, diagnostics, disclosure;
    result["schema"] = "silent-public-probe-v2";
    result["backend_observation_version"] = OBS_VERSION;
    result["base1761"] = base;
    result["mask146"] = mask;
    result["training_eligible"] = false;
    result["native_game_equivalence_verified"] = false;
    frame["engine_steps"] = e.steps;
    frame["in_battle"] = battle;
    frame["screen_enum"] = static_cast<int>(battle ? ScreenState::BATTLE : e.gc.screenState);
    frame["done"] = e.done();
    frame["turn"] = battle ? py::cast(e.bc.turn) : py::none();
    result["frame"] = frame;
    // Adapter-only list coordinates, including every historical dead position.
    // Never infer this list by sorting/filtering the five observation rows.
    py::dict adapter;
    py::list gameSlots;
    for (int i = 0; i < gameCount; ++i) {
        const int slot = static_cast<int>(e.bc.monsters.gameSlot[i]);
        if (slot < -1 || slot >= monsters)
            throw py::value_error("monster game list references an invalid sim row");
        gameSlots.append(slot);
    }
    adapter["schema"] = "silent-adapter-metadata-v1";
    adapter["in_battle"] = battle;
    adapter["game_count"] = gameCount;
    adapter["game_slots"] = gameSlots;
    result["adapter_metadata"] = adapter;
    counts["hand"] = hand; counts["draw"] = draw;
    counts["discard"] = discard; counts["exhaust"] = exhaust;
    counts["deck"] = deck; counts["relics"] = relics;
    counts["monsters"] = monsters; counts["potion_slots"] = potions;
    counts["nightmare_entries"] = battle ? static_cast<int>(e.bc.nightmares.size()) : 0;
    counts["multi_selected"] = battle ? e.multiSel.size() : 0;
    counts["choice_slot_domain"] = domain;
    counts["env_choice_count"] = e.choiceCount();
    capacities["base_hand"] = 10; capacities["base_deck"] = MAX_DECK;
    capacities["base_each_pile"] = MAX_PILE; capacities["base_relics"] = MAX_RELICS;
    capacities["base_monsters"] = 5; capacities["base_potion_slots"] = 5;
    capacities["base_choices"] = N_CHOICES; capacities["base_nightmares"] = 4;
    capacities["selected_storage"] = 10; capacities["a189_choices"] = 60;
#ifdef sts_card_manager_use_fixed_list
    capacities["pile_storage"] = "fixed_list";
    capacities["pile_storage_hard_limit"] = CardManager::MAX_GROUP_SIZE;
#else
    capacities["pile_storage"] = "vector";
    capacities["pile_storage_hard_limit"] = py::none();
#endif
    capacities["base_relics_complete"] = relics <= MAX_RELICS;
    capacities["base_nightmares_complete"] = !battle || e.bc.nightmares.size() <= 4;
    capacities["a189_choice_domain_fits"] = domain <= 60;
    result["capacities"] = capacities;

    py::list visibleHand, visibleDeck, nightmares, chosen;
    if (battle) for (int i = 0; i < hand; ++i) visibleHand.append(visibleCard(e.bc.cards.hand[i], i));
    for (int i = 0; i < deck; ++i) {
        const auto &c = e.gc.deck.cards[i];
        auto d = cardIdentity(c.id);
        d["slot"] = i;
        // OBS4 includes pending Lesson Learned upgrades before gc storage is
        // updated on combat exit. Preserve the displayed upgrade, not storage.
        d["upgraded"] = base.data()[OBS_DECK + CARD_W * i + 1] != 0;
        d["upgraded_source"] = "same_base_OBS4_deck_with_pending_upgrade_overlay";
        d["misc"] = static_cast<int>(c.misc);
        d["misc_source"] = "gc.deck.cards.misc_raw_storage_rendering_not_verified";
        visibleDeck.append(d);
    }
    result["hand_visible"] = visibleHand;
    result["deck_visible"] = visibleDeck;

    const bool combatSelect = battle && e.bc.inputState == InputState::CARD_SELECT;
    selection["combat_select_active"] = combatSelect;
    selection["multi_task"] = combatSelect && multiTask(e.bc.cardSelectInfo.cardSelectTask);
    selection["input_state"] = battle ? py::cast(static_cast<int>(e.bc.inputState)) : py::none();
    selection["task_enum"] = combatSelect ? py::cast(static_cast<int>(e.bc.cardSelectInfo.cardSelectTask)) : py::none();
    selection["task_name"] = combatSelect ? py::cast(cardSelectTaskStrings[static_cast<int>(e.bc.cardSelectInfo.cardSelectTask)]) : py::none();
    selection["pick_count"] = combatSelect ? py::cast(e.bc.cardSelectInfo.pickCount) : py::none();
    selection["can_pick_zero"] = combatSelect ? py::cast(e.bc.cardSelectInfo.canPickZero) : py::none();
    selection["can_pick_any_number"] = combatSelect ? py::cast(e.bc.cardSelectInfo.canPickAnyNumber) : py::none();
    if (combatSelect) for (int index : e.multiSel) {
        bounded(index, domain - 1, "selected original choice slot");
        chosen.append(index);
    }
    selection["selected_original_slots_in_order"] = chosen;
    selection["out_of_combat_select_active"] = !battle && e.gc.screenState == ScreenState::CARD_SELECT;
    if (!battle && e.gc.screenState == ScreenState::CARD_SELECT) {
        selection["grid_task_enum"] = static_cast<int>(e.gc.info.selectScreenType);
        selection["grid_pick_count"] = e.gc.info.toSelectCount;
        selection["grid_selected_count"] = e.gc.info.haveSelectedCards.size();
    }
    result["selection"] = selection;

    const char *kindNames[] = {"NONE", "CARD", "RELIC", "POTION", "GOLD", "KEY", "SKIP", "MAP_NODE",
        "EVENT_OPTION", "NEOW_OPTION", "REST_OPTION", "CARD_REMOVE", "OPEN_CHEST", "MATCH_CARD", "SINGING_BOWL"};
    py::list choices;
    int described = 0, legal = 0;
    for (int i = 0; i < domain; ++i) {
        const float *row = base.data() + OBS_CHOICES + i * CHOICE_W;
        const int kind = static_cast<int>(row[0]);
        bounded(kind, 14, "choice kind");
        py::dict d;
        d["slot"] = i; d["sim_action"] = ACT_CHOOSE + i;
        d["kind"] = kind; d["kind_name"] = kindNames[kind];
        d["described"] = kind != 0;
        d["parameters"] = py::make_tuple(row[1], row[2], row[3], row[4]);
        d["parameter_schema"] = "sts-env-choice-row-v4-context-dependent";
        d["legal"] = mask.data()[ACT_CHOOSE + i] != 0;
        d["source_ref"] = choiceSource(e, i);
        if (kind == static_cast<int>(ChoiceKind::CARD)) d["card_identity"] = cardIdentity(static_cast<CardId>(static_cast<int>(row[1]) - 1));
        choices.append(d);
        described += kind != 0;
        legal += mask.data()[ACT_CHOOSE + i] != 0;
    }
    counts["described_choices"] = described;
    counts["legal_choices"] = legal;
    result["counts"] = counts;
    result["choices"] = choices;

    py::dict counters;
    if (battle) {
        counters["cards_played_this_turn"] = e.bc.player.cardsPlayedThisTurn;
        counters["attacks_played_this_turn"] = e.bc.player.attacksPlayedThisTurn;
        counters["skills_played_this_turn"] = e.bc.player.skillsPlayedThisTurn;
        counters["cards_discarded_this_turn"] = e.bc.player.cardsDiscardedThisTurn;
        int slot = 0;
        for (const auto &n : e.bc.nightmares) {
            py::dict d;
            d["slot"] = slot;
            d["card"] = visibleCard(n.first, slot++);
            d["amount"] = n.second;
            d["source_ref"] = "bc.nightmares public provenance pending";
            nightmares.append(d);
        }
    }
    result["turn_counters"] = counters;
    diagnostics["nightmares"] = nightmares;
    diagnostics["nightmare_public_source_verified"] = false;
    diagnostics["classification"] = "simulation_diagnostics_not_policy_input";
    result["simulation_diagnostics"] = diagnostics;
    disclosure["base1761"] = "existing_OBS4_no_additional_public_fidelity_claim";
    disclosure["hand_visible"] = "visible_container_fields_public_rendering_semantics_pending";
    disclosure["deck_visible"] = "master_deck_fields_public_rendering_semantics_pending";
    disclosure["turn_counters"] = "simulation_counters_public_event_reconstruction_pending";
    disclosure["selection"] = "current_selection_fields_and_recorded_choice_order";
    disclosure["choices"] = "same_base_public_choice_rows_no_hidden_draw_index";
    disclosure["simulation_diagnostics"] = "not_admitted_to_policy";
    disclosure["adapter_metadata"] = "complete_sim_game_list_for_adapter_only_not_state_or_policy_input";
    result["field_disclosure"] = disclosure;
    if (e.steps != stepBefore) throw py::value_error("Env changed during probe");
    return result;
}

} // namespace

PYBIND11_MODULE(sts_public_probe, m) {
    py::module_::import("sts_env"); // Reuse its registered Env type; no new game object.
    m.attr("SCHEMA") = "silent-public-probe-v2";
    m.attr("BACKEND_OBS_VERSION") = OBS_VERSION;
    m.def("inspect_env", &inspectEnv, py::arg("env"),
          "Read one Env with the GIL held. Does not advance, clone, or modify it.");
}
