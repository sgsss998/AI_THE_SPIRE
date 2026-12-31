#include <pybind11/pybind11.h>
#include "env/Env.h"
#include "constants/MonsterIntents.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_boss_threshold_position,m) {
    m.def("current",[](const env::Env& env) {
        if(!env.inBattle || env.bc.monsters.monsterCount!=1 || env.bc.monsters.arr[0].id!=MonsterId::SLIME_BOSS)
            throw std::invalid_argument("Expected one living Slime Boss");
        const auto& b=env.bc;
        const auto& boss=b.monsters.arr[0];
        const auto move=boss.moveHistory[0];
        const char* label=move==MMID::SLIME_BOSS_GOOP_SPRAY?"goop":move==MMID::SLIME_BOSS_PREPARING?"prepare":
            move==MMID::SLIME_BOSS_SLAM?"slam":move==MMID::SLIME_BOSS_SPLIT?"split":"other";
        return py::make_tuple(label,int(getVisibleIntent(boss,b))+1,boss.curHp,boss.maxHp,b.turn,
                   boss.hasStatus<MS::POISON>()?boss.getStatus<MS::POISON>():0);
    });
    m.def("strikes",[](env::Env& env) {
        auto& cards=env.bc.cards;auto& draw=cards.drawPile;
        if(!env.inBattle || draw.size()<5)throw std::invalid_argument("Need at least five available draw cards");
        for(int j=0;j<5;++j) {
            auto& c=draw[draw.size()-1-j];const int uid=c.uniqueId;
            if(c.id==CardId::BLOOD_FOR_BLOOD)--cards.drawPileBloodCardCount;
            c=CardInstance(CardId::STRIKE_GREEN,false);c.uniqueId=uid;
        }
    });
}
