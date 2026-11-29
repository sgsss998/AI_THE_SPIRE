// Reproduce the original probe inventory before publishing the selected card.
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
PYBIND11_MODULE(_r7_seed15_oil_fixture,m) {
    m.def("ordinary",[](Env &e){
        auto &b=e.bc;
        if(e.gc.seed!=15||e.gc.floorNum!=3||!e.inBattle||e.done()||b.inputState!=InputState::PLAYER_NORMAL||
           b.player.curHp!=34||b.cards.cardsInHand!=7||b.cards.hand[0].id!=CardId::BACKSTAB||
           b.cards.hand[2].id!=CardId::DEFEND_GREEN||b.cards.hand[2].cost!=1||b.cardRandomRng.counter!=0||
           b.potions[0]!=Potion::EXPLOSIVE_POTION)throw std::invalid_argument("Different opening");
        b.cards.hand[2].costForTurn=0;
        for(int i=0;i<6;i++)b.cardRandomRng.random(3);
        b.potions[0]=Potion::SNECKO_OIL;
    });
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
        b.potions[0]=Potion::SNECKO_OIL;
    });
}
