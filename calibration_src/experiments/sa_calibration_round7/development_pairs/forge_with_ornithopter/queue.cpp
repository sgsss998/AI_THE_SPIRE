#include <array>
#include <cstring>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "combat/Actions.h"

using namespace sts;
using sts::env::Env;

struct ForgeEffect {
    ActionFunction effect;
    int code;

    void operator()(BattleContext& context) const { effect(context); }
};

static bool sameAction(const BattleContext& battle, int index, const Action& expected) {
    const auto& queue = battle.actionQueue;
    return queue.bits[index] == expected.clearOnCombatVictory &&
           std::strcmp(queue.arr[index].target_type().name(), expected.actFunc.target_type().name()) == 0;
}

static bool eligible(const Env& env, int step, int slot, bool empty) {
    const auto& battle = env.bc;
    if (env.done() || !env.inBattle || env.steps != step || slot < 0 || slot >= battle.potionCapacity)
        return false;
    return battle.inputState == InputState::CARD_SELECT &&
           battle.cardSelectInfo.cardSelectTask == CardSelectTask::DISCARD &&
           battle.cardSelectInfo.pickCount == 1 &&
           battle.player.hasRelic<RelicId::TOY_ORNITHOPTER>() &&
           battle.curCardQueueItem.card.id == CardId::DAGGER_THROW &&
           battle.actionQueue.size == 1 && battle.cardQueue.size == 0 &&
           sameAction(battle, battle.actionQueue.front, Actions::OnAfterCardUsed()) &&
           battle.potions[slot] == (empty ? Potion::EMPTY_POTION_SLOT : Potion::BLESSING_OF_THE_FORGE);
}

static void settle(Env& env, int step, int slot, bool removed) {
    if (!eligible(env, step, slot, removed))
        throw std::invalid_argument("Wrong discard screen, bottle or pending Dagger Throw");
    auto& battle = env.bc;
    if (removed) {
        battle.potions[slot] = Potion::BLESSING_OF_THE_FORGE;
        ++battle.potionCount;
    }
    auto& queue = battle.actionQueue;
    const int before = queue.size;
    const int first = queue.back;
    battle.drinkPotion(slot);
    const int second = (first + 1) % queue.getCapacity();
    if (queue.size != before + 2 || battle.inputState != InputState::CARD_SELECT ||
        !sameAction(battle, first, Actions::UpgradeAllCardsInHand()) ||
        !sameAction(battle, second, Actions::HealPlayer(5)))
        throw std::logic_error("Unexpected effect order for the Forge and Toy Ornithopter");

    // Check the amount on an independent copy, even if the player really has full HP.
    auto trial = battle;
    trial.player.maxHp = 12;
    trial.player.curHp = 1;
    const int initialHp = trial.player.curHp;
    queue.arr[second](trial);
    if (trial.player.curHp != initialHp + 5)
        throw std::logic_error("Unexpected healing magnitude for Toy Ornithopter");

    const int code = (int(Potion::BLESSING_OF_THE_FORGE) + 1) * 6;
    queue.arr[first] = ForgeEffect{std::move(queue.arr[first]), code};
    queue.arr[second] = ForgeEffect{std::move(queue.arr[second]), code + 1};
}

PYBIND11_MODULE(_r7_toy_forge_queue, m) {
    m.def("allowed", &eligible);
    m.def("settle", &settle);
    m.def("queue", [](const Env& env) {
        std::array<int, 50> effects{};
        if (env.inBattle && !env.done()) {
            const auto& queue = env.bc.actionQueue;
            for (int j = 0; j < queue.size; ++j) {
                auto* tag = queue.arr[(queue.front + j) % queue.getCapacity()].target<ForgeEffect>();
                if (tag) effects.at(j) = tag->code;
            }
        }
        return effects;
    });
}
