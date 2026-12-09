#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_boss_chest_variants,m) {
    m.def("configure_copy", [](const env::Env& origin,env::Env& copy,int keys,int bank,int hp,const std::vector<int>& extras) {
        if(&origin==&copy || origin.steps!=copy.steps || origin.inBattle || copy.inBattle ||
                origin.gc.floorNum!=copy.gc.floorNum || !copy.gc.hasRelic(RelicId::MAW_BANK) ||
                keys<0||keys>7||bank< -1||bank>1||hp<1||hp>copy.gc.maxHp)
            throw std::invalid_argument("Configure a distinct boss reward clone");
        auto &g=copy.gc;
        g.redKey=(keys&1)!=0;g.greenKey=(keys&2)!=0;g.blueKey=(keys&4)!=0;g.curHp=hp;
        if(bank<0)g.relics.remove(RelicId::MAW_BANK);
        else g.relics.getRelicValueRef(RelicId::MAW_BANK)=bank;
        for(int value:extras){auto id=static_cast<RelicId>(value);
            if(g.hasRelic(id))throw std::invalid_argument("Duplicate fixture relic");
            g.relics.add({id,-1});
        }
    });
}
