#include <pybind11/pybind11.h>
#include <stdexcept>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_mixed_dagger_entry,m) {
    m.def("prepare",[](env::Env &env,int weak) {
        auto &g=env.gc;
        if(env.steps || env.inBattle || g.ascension!=20 || g.cc!=CharacterClass::SILENT || g.seed!=35)
            throw std::invalid_argument("Requires an untouched Silent A20 seed 35 start");
        g.transitionToAct(2);g.transitionToAct(3);
        g.curMapNodeX=3;g.curMapNodeY=14;g.curRoom=Room::REST;g.floorNum=49;
        g.curHp=g.maxHp=66;g.gold=99;g.obtainPotion(Potion::FAIRY_POTION);
        g.boss=MonsterEncounter::AWAKENED_ONE;g.secondBoss=MonsterEncounter::DONU_AND_DECA;
        g.deck=Deck{};Card dagger(CardId::RITUAL_DAGGER);dagger.misc=400;
        g.obtainRelic(RelicId::LANTERN);
        // The original CardGroup.addToBottom inserts at index zero. Reproduce the captured starting deck in its physical order.
        for(int i=0;i<4;++i)g.deck.obtainRaw(Card(CardId::NIGHTMARE,1));
        for(int i=0;i<6;++i){auto card=dagger;if(i==2)card.misc=weak;g.deck.obtainRaw(card);}
    });
}
