#include <pybind11/pybind11.h>
#include <stdexcept>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_fight_entry,m) {
    m.def("enter",[](env::Env &e,int floor,bool heart){
        auto &g=e.gc;
        if(e.steps||e.inBattle||g.act!=1||g.ascension!=20||g.cc!=CharacterClass::SILENT||
              (heart?(floor!=6&&floor!=56):(floor!=5&&floor!=55)))
            throw std::invalid_argument("Expected fresh Silent A20 and a designated Act 4 location");
        for(auto k:{Key::RUBY_KEY,Key::SAPPHIRE_KEY,Key::EMERALD_KEY})g.obtainKey(k);
        for(int a=2;a<=4;a++)g.transitionToAct(a);
        g.curMapNodeY=heart?2:1;g.curMapNodeX=3;
        g.floorNum=floor-1;g.curRoom=g.map->getNode(3,g.curMapNodeY).room;
    });
}
