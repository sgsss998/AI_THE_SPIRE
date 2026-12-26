#include <array>
#include <vector>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;

struct DeferredMemoryDrink {
    ActionFunction effect;
    int wire;
    void operator()(BattleContext& b) const { effect(b); }
};

PYBIND11_MODULE(_r7_liquid_belt, m) {
    m.def("pending_counts", [](const Env& e,int step) {
        if(!e.inBattle || e.done() || e.steps!=step)throw std::invalid_argument("Expired queue observation");
        return std::array<int,2>{e.bc.actionQueue.size,e.bc.cardQueue.size};
    });
    m.def("queue", [](const Env& e) {
        std::array<int,50> out{};
        if (e.inBattle && !e.done()) {
            const auto& q=e.bc.actionQueue;
            for(int i=0;i<q.size;i++) {
                const auto *tag=q.arr[(q.front+i)%50].target<DeferredMemoryDrink>();
                if(tag) out[i]=tag->wire*6;
            }
        }
        return out;
    });
    m.def("drink", [](Env& e,int step,int slot,int wire) {
        auto& b=e.bc;
        if(e.done() || !e.inBattle || e.steps!=step || b.inputState!=InputState::CARD_SELECT
           || b.cardSelectInfo.cardSelectTask!=CardSelectTask::LIQUID_MEMORIES_POTION
           || b.cardSelectInfo.pickCount!=1 || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>()
           || b.player.hasRelic<RelicId::SACRED_BARK>() || slot<0 || slot>=b.potionCapacity
           || b.potionCount<1 || int(b.potions[slot])+1!=wire)
            throw std::invalid_argument("Expired Liquid Memories inventory");
        auto potion=b.potions[slot];
        auto& q=b.actionQueue;
        int old=q.size,pos=q.back;
        if(old!=0 || b.cardQueue.size!=0 || (potion!=Potion::EXPLOSIVE_POTION &&
           (potion!=Potion::GAMBLERS_BREW || b.cards.cardsInHand<1)))
            throw std::invalid_argument("Unsupported deferred potion");
        b.drinkPotion(slot);
        if(q.size!=old+1 || b.inputState!=InputState::CARD_SELECT)
            throw std::runtime_error("Expected one queued effect and the original grid");
        auto& fn=q.arr[pos];
        fn=DeferredMemoryDrink{std::move(fn),wire};
        ++e.steps;
    });
    // exitBattle retains the source battle until a later map or battle input.
    m.def("settled_piles", [](const Env& e,int selectionStep) {
        if(e.steps!=selectionStep+1 ||
           (!e.inBattle && e.bc.outcome!=Outcome::PLAYER_VICTORY))
            throw std::invalid_argument("No current selection receipt");
        using Row=std::array<int,7>;
        auto row=[](const CardInstance& c)->Row {
            return {int(c.id)+1,c.uniqueId,c.upgraded,c.cost,c.costForTurn,c.freeToPlayOnce,c.specialData};
        };
        const auto& c=e.bc.cards;
        std::vector<Row> hand,discard;
        for(int i=0;i<c.cardsInHand;i++)hand.push_back(row(c.hand[i]));
        for(const auto& card:c.discardPile)discard.push_back(row(card));
        return pybind11::make_tuple(hand,discard);
    });
}
