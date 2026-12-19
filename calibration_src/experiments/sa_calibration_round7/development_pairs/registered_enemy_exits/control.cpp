#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_registered_curl_control,m){
    m.def("select_hit_thresholds", [](const env::Env &source,env::Env &copy) {
        if (&source==&copy || !source.inBattle || !copy.inBattle || copy.bc.monsters.monsterCount!=3)
            throw std::invalid_argument("The control requires an independent three-louse combat");
        int registered[3]={13,11,16};
        int changed[3]={7,8,16};
        for (int i=0;i<3;i++) {
            const auto &m=copy.bc.monsters.arr[i];
            if (m.idx!=i || m.id!=(i==2?MonsterId::GREEN_LOUSE:MonsterId::RED_LOUSE) ||
                m.curHp!=registered[i] || m.block!=0 || m.maxHp!=registered[i] ||
                !m.hasStatus<MonsterStatus::CURL_UP>() || m.getStatus<MonsterStatus::CURL_UP>()!=9)
                throw std::invalid_argument("Original HP, slot, block, or Curl Up differs");
        }
        for(int i=0;i<3;i++)copy.bc.monsters.arr[i].curHp=changed[i];
    });
}
