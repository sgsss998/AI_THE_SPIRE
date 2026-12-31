#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_fourth_common_room,m) {
    m.def("prepare",[](env::Env& e,bool heart,int hp,bool pyramid) {
        if(e.inBattle||e.steps||e.gc.ascension!=20||e.gc.cc!=CharacterClass::SILENT)throw std::runtime_error("Requires a fresh Silent A20 before combat");
        auto& g=e.gc;
        for(const auto key:{Key::RUBY_KEY,Key::EMERALD_KEY,Key::SAPPHIRE_KEY})g.obtainKey(key);
        for(int a=2;a<=4;++a)g.transitionToAct(a);
        g.curMapNodeY=heart?2:1;g.curMapNodeX=3;g.floorNum=heart?55:54;g.curRoom=g.map->getNode(3,g.curMapNodeY).room;
        g.deck=Deck{};
        if(pyramid){
            g.obtainRelic(RelicId::RUNIC_PYRAMID);
            g.deck.obtainRaw(Card(CardId::ASCENDERS_BANE));
            for(auto id:{CardId::DEADLY_POISON,CardId::DEADLY_POISON,CardId::CATALYST,CardId::CATALYST,CardId::CATALYST,CardId::WRAITH_FORM,CardId::ADRENALINE}){
                Card card(id);card.upgrade();g.deck.obtainRaw(card);
            }
        }else{
        Card dagger(CardId::RITUAL_DAGGER);dagger.misc=208;
        g.deck.obtainRaw(Card(CardId::ASCENDERS_BANE));g.deck.obtainRaw(dagger);g.deck.obtainRaw(dagger);
        for(auto id:{CardId::DEFEND_GREEN,CardId::STRIKE_GREEN,CardId::SURVIVOR,CardId::NEUTRALIZE})g.deck.obtainRaw(Card(id));
        }
        g.maxHp=66;g.curHp=hp;g.gold=99;
    });
}
