#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_r7_courier_colored_input,m){
    m.def("source",[](const sts::env::Env& e){return e.gc.seed;});
    m.def("apply",[](sts::env::Env& e,int slot,int card,int quote,std::uint64_t a,std::uint64_t b,bool pitch){
        auto& g=e.gc;
        if(e.done()||e.inBattle||g.curRoom!=sts::Room::SHOP||g.screenState!=sts::ScreenState::SHOP_ROOM||
           !g.hasRelic(sts::RelicId::THE_COURIER)||slot<0||slot>4||int(g.info.shop.cards[slot].id)!=card||
           g.info.shop.cardPrice(slot)!=quote||g.gold<quote||(!a&&!b))
            throw std::invalid_argument("Expired original Courier input");
        auto& rand=g.mathUtilRng;
        rand.seed0=a;rand.seed1=b;
        if(pitch)rand.random();
    });
}
