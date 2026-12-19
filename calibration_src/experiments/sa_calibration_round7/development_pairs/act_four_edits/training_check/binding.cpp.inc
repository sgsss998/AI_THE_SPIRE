#include "sim/search/BattleScumSearcher2.h"
using namespace sts::search;
namespace fourth {
py::dict battle(const BattleContext& b) {
    py::dict d;d["outcome"]=static_cast<int>(b.outcome);d["turn"]=b.turn;d["hp"]=b.player.curHp;d["energy"]=b.player.energy;d["block"]=b.player.block;
    d["surrounded"]=b.player.hasStatus<PlayerStatus::SURROUNDED>();d["facing"]=b.player.lastTargetedMonster;
    py::list actors;
    for(int j=0;j<b.monsters.monsterCount;++j){
        auto& a=b.monsters.arr[j];actors.append(py::make_tuple(static_cast<int>(a.id),a.curHp,a.maxHp,a.block,static_cast<int>(a.moveHistory[0]),a.poison,a.isTargetable()));
    }
    d["actors"]=actors;py::list piles;
    auto face=[](const CardInstance& c){return py::make_tuple(static_cast<int>(c.id),c.uniqueId,c.getUpgradeCount(),c.specialData,c.costForTurn);};
    py::list hand;for(int j=0;j<b.cards.cardsInHand;++j)hand.append(face(b.cards.hand[j]));piles.append(hand);
    for(auto group:{&b.cards.drawPile,&b.cards.discardPile,&b.cards.exhaustPile}){
        py::list out;for(auto& card:*group)out.append(face(card));piles.append(out);
    }
    d["piles"]=piles;return d;
}
bool relevant(const Env& e){return e.inBattle && e.gc.act==4 && (e.bc.encounter==MonsterEncounter::SHIELD_AND_SPEAR||e.bc.encounter==MonsterEncounter::THE_HEART);}
py::dict branch(const Env& e,int raw) {
    if(!e.inBattle || !e.isValid(raw))throw std::invalid_argument("Expected a legal battle input");
    BattleContext copy(e.bc);
    search::BattleScumSearcher2 enumerator(copy);search::BattleScumSearcher2::Node menu;enumerator.enumerateActionsForNode(menu,copy);
    search::Action requested;
    if(raw<ACT_POTION)requested=search::Action(ActionType::CARD,raw/5,raw%5);
    else if(raw<ACT_DISCARD)requested=search::Action(ActionType::POTION,(raw-ACT_POTION)/5,(raw-ACT_POTION)%5);
    else if(raw<ACT_END_TURN)requested=search::Action(ActionType::POTION,raw-ACT_DISCARD,-1);
    else if(raw==ACT_END_TURN)requested=search::Action(ActionType::END_TURN);
    else if(raw==ACT_CONFIRM){int bits=0;for(auto k:e.multiSel)bits|=1<<k;requested=search::Action(ActionType::MULTI_CARD_SELECT,bits);}
    else requested=search::Action(ActionType::SINGLE_CARD_SELECT,raw-ACT_CHOOSE);
    bool present=false;for(auto& edge:menu.edges)if(edge.action==requested)present=true;
    if(!requested.isValidAction(copy))throw std::invalid_argument("Search refuses this actual action");
    if(raw==ACT_CONFIRM)requested.executeOrdered(copy,e.multiSel);else requested.execute(copy);
    auto result=battle(copy);result["enumerated"]=present;return result;
}
}
PYBIND11_MODULE(CURRENT_MODULE,m){
#ifdef _OPENMP
    m.attr("openmp")=true;
#else
    m.attr("openmp")=false;
#endif
    m.def("step",[](Env& e,int a){return e.step(a);});m.def("copy",[](Env& dst,const Env& src){dst=src;});
    m.def("relevant",&fourth::relevant);m.def("branch",&fourth::branch);
    m.def("battle",[](const Env& e){return fourth::battle(e.bc);});
    py::class_<VecEnv>(m,"Batch",py::module_local())
        .def(py::init<int,int,int,std::int64_t,bool,bool,const py::object&,double,int,double>(),py::arg("count"),py::arg("ascension")=20,py::arg("threads")=1,py::arg("max_steps")=0,py::arg("final_act")=true,py::arg("record")=true,py::arg("characters")="SILENT",py::arg("start_share")=0.,py::arg("start_max")=0,py::arg("thin_share")=0.)
        .def("reset",&VecEnv::reset).def("step",&VecEnv::step).def("pop_episodes",&VecEnv::popEpisodes)
        .def("_fixture",[](VecEnv& b,int i,const Env& e){if(i<0||i>=b.n)throw std::out_of_range("slot");b.envs.at(i)=e;b.refresh(i);})
        .def("_state",[](VecEnv& b,int i,bool finished){if(finished && b.finished.at(i).empty())throw std::invalid_argument("No finished episode in this slot");return finished?b.finished.at(i).back():b.envs.at(i);})
        .def_readonly("obs",&VecEnv::obs).def_readonly("mask",&VecEnv::mask).def_readonly("final_obs",&VecEnv::finalObs)
        .def_readonly("terminated",&VecEnv::terminated).def_readonly("truncated",&VecEnv::truncated).def_readonly("won",&VecEnv::won).def_readonly("seed",&VecEnv::seed);
}
