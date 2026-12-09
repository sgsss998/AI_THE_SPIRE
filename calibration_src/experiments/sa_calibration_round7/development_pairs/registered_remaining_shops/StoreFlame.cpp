#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_store_flame_payment,m){
    m.def("pay",[](env::Env &env,int step,int slot,int item,int price,unsigned long long first,unsigned long long second,bool pitch,int count){
        auto &gc=env.gc;auto &rng=gc.mathUtilRng;
        if(env.inBattle || env.done() || env.steps!=step || gc.curRoom!=Room::SHOP || gc.screenState!=ScreenState::SHOP_ROOM ||
           slot<7 || slot>9 || int(gc.info.shop.relics[slot-7])!=item || gc.info.shop.relicPrice(slot-7)!=price || price<=0 || gc.gold<price ||
           rng.seed0!=first || rng.seed1!=second || !(first||second) || gc.hasRelic(RelicId::THE_COURIER) ||
           !((RelicId(item)==RelicId::HAPPY_FLOWER && count==0) || (RelicId(item)==RelicId::BOTTLED_FLAME && count>0 && count<=gc.deck.size())))
            throw std::invalid_argument("Changed merchant purchase or attack card list");
        if(pitch)rng.random();
        for(int i=0;i<count;++i)rng.random();
        rng.random(2);rng.random(4);rng.randomBoolean();rng.random();
    });
}
