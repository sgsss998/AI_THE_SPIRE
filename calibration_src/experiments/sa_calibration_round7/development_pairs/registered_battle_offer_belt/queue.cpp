#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using sts::env::Env;
using namespace sts;

struct OfferedPotion {
    ActionFunction action;
    int code;
    void operator()(BattleContext& battle) const { action(battle); }
};

PYBIND11_MODULE(_r7_battle_offer_queue, m) {
    m.def("queue", [](const Env& env) {
        std::array<int,50> result{};
        if (!env.inBattle || env.done()) return result;
        const auto& queue=env.bc.actionQueue;
        for (int i=0; i<queue.size; ++i) {
            const auto* entry=queue.arr[(queue.front+i)%50].target<OfferedPotion>();
            if (entry) result[i]=entry->code;
        }
        return result;
    });
    m.def("empty", [](const Env& env) {return env.inBattle && !env.done() && env.bc.actionQueue.size==0 && env.bc.cardQueue.size==0;});
    m.def("take", [](Env& env,int step,int slot,int wire,bool drink) {
        if (!env.inBattle || env.done() || env.steps!=step) throw std::invalid_argument("Expired battle");
        auto& current=env.bc;
        if (current.inputState!=InputState::CARD_SELECT || current.cardSelectInfo.cardSelectTask!=CardSelectTask::DISCOVERY ||
            current.potionCapacity!=2 || current.potionCount!=1 || slot<0 || slot>=2 || int(current.potions[slot])+1!=wire ||
            current.actionQueue.size || current.cardQueue.size || current.player.hasRelic<RelicId::SACRED_BARK>() || current.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("Offer or second potion changed");
        auto type=current.potions[slot];
        if (type!=Potion::COLORLESS_POTION && type!=Potion::GAMBLERS_BREW && type!=Potion::FAIRY_POTION) throw std::invalid_argument("Different bottle type");
        if (drink && (type==Potion::FAIRY_POTION || (type==Potion::GAMBLERS_BREW && !current.cards.cardsInHand))) throw std::invalid_argument("Inactive potion");
        Env staged=env;
        auto& battle=staged.bc;auto& queue=battle.actionQueue;
        if (drink) {
            int prior=queue.back;battle.drinkPotion(slot);
            if (queue.size!=1 || battle.inputState!=InputState::CARD_SELECT) throw std::runtime_error("Queued action advanced the visible offer");
            auto& action=queue.arr[prior];action=OfferedPotion{std::move(action),wire*6};
        } else battle.discardPotion(slot);
        ++staged.steps;env=std::move(staged);
    });
}
