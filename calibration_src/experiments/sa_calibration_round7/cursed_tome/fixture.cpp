#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_tome_fixture,m){
    m.def("hold",[](env::Env& e,int mask,int seed,bool charm){
        auto &g=e.gc;
        if(e.inBattle||e.done()||g.screenState!=ScreenState::EVENT_SCREEN||g.curEvent!=Event::CURSED_TOME||g.info.eventData!=4)
            throw std::invalid_argument("Expected an active last page of Cursed Tome");
        const RelicId types[]={RelicId::NECRONOMICON,RelicId::ENCHIRIDION,RelicId::NILRYS_CODEX};
        for(int j=0;j<3;++j)if(mask&(1<<j))g.obtainRelic(types[j]);
        if(mask&8)g.obtainRelic(RelicId::CIRCLET);
        if(charm)g.obtainRelic(RelicId::OMAMORI);
        g.miscRng=Random(seed);
    });
    m.def("rng",[](const env::Env& e){return std::make_tuple(e.gc.miscRng.counter,e.gc.miscRng.seed0,e.gc.miscRng.seed1);});
}
