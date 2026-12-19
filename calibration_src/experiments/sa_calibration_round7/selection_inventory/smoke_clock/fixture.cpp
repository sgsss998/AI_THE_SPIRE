// Reproduce the two externally observed pocket contents before the UNMODIFIED v39 capture.
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
PYBIND11_MODULE(_r7_seed15_smoke_fixture,m) {
    m.def("fork",[](Env &e) {
        auto &b=e.bc;
        if (e.gc.seed!=15 || e.gc.floorNum!=3 || !e.inBattle || e.done() ||
            b.player.curHp!=34 || b.player.energy!=0 || b.inputState!=InputState::CARD_SELECT ||
            b.cardSelectInfo.cardSelectTask!=CardSelectTask::DISCARD || e.multiSel.size()!=1 ||
            b.cards.hand[e.multiSel[0]].id!=CardId::STRIKE_GREEN || b.cards.cardsInHand!=2 ||
            b.monsters.monsterCount!=1 || b.monsters.arr[0].id!=MonsterId::JAW_WORM ||
            b.monsters.arr[0].curHp!=18 || b.potions[0]!=Potion::EXPLOSIVE_POTION)
            throw std::invalid_argument("Not the observed original seed fifteen boundary");
        if (b.potionCount!=1 || b.potions[1]!=Potion::EMPTY_POTION_SLOT) throw std::invalid_argument("Different initial inventory");
        b.potions[0]=Potion::FRUIT_JUICE;b.potions[1]=Potion::SMOKE_BOMB;b.potionCount=2;
    });
}
