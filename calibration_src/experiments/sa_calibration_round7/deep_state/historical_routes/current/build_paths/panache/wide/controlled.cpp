#include <pybind11/pybind11.h>
#include "env/Env.h"
#include <stdexcept>
using namespace sts;
PYBIND11_MODULE(_r7_panache_wide_check,m){
    m.def("waiting",[](const env::Env &e){return !e.inBattle && e.gc.floorNum==0 && e.gc.act==1 && e.gc.screenState==ScreenState::MAP_SCREEN;});
    m.def("prepare",[](env::Env &e){
        auto &g=e.gc;
        if(e.inBattle || g.seed!=35 || g.cc!=CharacterClass::SILENT || g.ascension!=20 || g.act!=1 || g.floorNum!=0)
            throw std::invalid_argument("Expected a fresh Silent A20 seed 35");
        g.transitionToAct(2);g.transitionToAct(3);g.curMapNodeX=3;g.curMapNodeY=8;g.floorNum=43;
        g.curRoom=g.map->getNode(3,8).room;
        auto &origin=g.map->getNode(3,8);origin.edgeCount=1;origin.edges[0]=3;
        g.map->getNode(3,9).room=Room::MONSTER;
        g.monsterList.clear();g.monsterList.push_back(MonsterEncounter::JAW_WORM_HORDE);g.monsterListOffset=0;
        g.deck=Deck{};
        g.deck.obtainRaw(Card(CardId::PANACHE));
        for(int i=0;i<6;i++)g.deck.obtainRaw(Card(CardId::DEFLECT));
    });
    m.def("counter",[](env::Env &e,int n){
        if(!e.inBattle || e.gc.floorNum!=44 || e.bc.encounter!=MonsterEncounter::JAW_WORM_HORDE ||
           !e.bc.player.hasStatus<PlayerStatus::PANACHE>() || (n!=1 && n!=2))
            throw std::invalid_argument("Wrong controlled Panache position");
        e.bc.player.panacheCounter=n;
    });
}
