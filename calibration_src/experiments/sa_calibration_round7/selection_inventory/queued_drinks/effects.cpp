// Run only the original combat potion operations whose power change is regression-tested.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include <array>
using namespace sts;
using namespace sts::env;
struct VisiblePowerPotion {
    ActionFunction original;
    int code;
    void operator()(BattleContext &bc) const { original(bc); }
};
PYBIND11_MODULE(_r7_hand_power_belt,m) {
    m.def("queue", [](const Env &e) {
        std::array<int,50> out{};
        if (e.done() || !e.inBattle) return out;
        const auto &q=e.bc.actionQueue;
        for (int n=0;n<q.size;++n) {
            auto entry=q.arr[(q.front+n)%50].target<VisiblePowerPotion>();
            if (entry) out[n]=entry->code;
        }
        return out;
    });
    m.def("drink",[](Env &e,int step,int task,int slot,int wire) {
        auto &b=e.bc;
        if (e.done() || !e.inBattle || e.steps!=step || b.inputState!=InputState::CARD_SELECT ||
            int(b.cardSelectInfo.cardSelectTask)!=task || slot<0 || slot>=b.potionCapacity ||
            int(b.potions[slot])+1!=wire || b.potionCount<1 || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("Unbound physical potion or unverified relic hook");
        int count=1;
        switch (b.potions[slot]) {
            case Potion::FLEX_POTION: case Potion::SPEED_POTION: count=2; break;
            case Potion::BLOCK_POTION: case Potion::ANCIENT_POTION: case Potion::DUPLICATION_POTION:
            case Potion::STRENGTH_POTION: case Potion::ESSENCE_OF_STEEL: case Potion::DEXTERITY_POTION:
            case Potion::ENERGY_POTION: case Potion::GHOST_IN_A_JAR: case Potion::LIQUID_BRONZE: break;
            default:throw std::invalid_argument("This potion has a different use method");
        }
        auto &q=b.actionQueue;
        if (q.size+count>=50) throw std::invalid_argument("No space for the pending effect");
        const int start=q.back,prior=q.size;
        b.drinkPotion(slot);
        if (q.size!=prior+count || b.inputState!=InputState::CARD_SELECT)
            throw std::runtime_error("Expected one potion with ordinary, deferred power effects");
        for (int i=0;i<count;++i) {
            auto &fn=q.arr[(start+i)%50];
            // The earlier queued effect is the gain; the second is the delayed turn-end debit.
            fn=VisiblePowerPotion{std::move(fn),wire*6+i};
        }
        ++e.steps;
    });
}
