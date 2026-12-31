#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_registered_choke_control,m) {
    m.def("without_choke", [](const env::Env &original,env::Env &copy,int slot,int stacks){
        if(&original==&copy || !original.inBattle || !copy.inBattle || slot<0 ||
            slot>=copy.bc.monsters.monsterCount || slot>=original.bc.monsters.monsterCount || stacks<=0)
            throw std::invalid_argument("Independent in-battle control required");
        auto &c=copy.bc.monsters.arr[slot];
        const auto &o=original.bc.monsters.arr[slot];
        if(c.id!=o.id || c.idx!=slot || !c.isAlive() || c.curHp!=o.curHp || c.block<=0 ||
           (c.id!=MonsterId::RED_LOUSE && c.id!=MonsterId::GREEN_LOUSE) ||
           !c.hasStatus<MonsterStatus::CHOKED>() || c.getStatus<MonsterStatus::CHOKED>()!=stacks)
            throw std::invalid_argument("Choke owner or amount differs from the source");
        c.removeStatus<MonsterStatus::CHOKED>();
    });

    m.def("settle_choke", [](env::Env &game,int slot,int kind,int maximum,int amount,int block) {
        if(!game.inBattle || game.done() || game.bc.monsters.monstersAlive<1 || slot<0 || slot>=game.bc.monsters.monsterCount)return false;
        auto &m=game.bc.monsters.arr[slot];
        if((m.id!=MonsterId::RED_LOUSE && m.id!=MonsterId::GREEN_LOUSE) || m.idx!=slot || int(m.id)+1!=kind || m.maxHp!=maximum ||
            m.curHp!=0 || m.isAlive() || m.halfDead || amount<=0 || !m.hasStatus<MonsterStatus::CHOKED>() ||
            m.getStatus<MonsterStatus::CHOKED>()!=amount || m.block!=block)return false;
        m.block=0;m.removeStatus<MonsterStatus::CHOKED>();
        return true;
    });

    m.def("settle_horn",[](env::Env &game,int slot,int kind,int maximum,int poison,int strength) {
        if(!game.inBattle || game.done() || slot<0 || slot>=game.bc.monsters.monsterCount || game.bc.monsters.monstersAlive<1)return false;
        auto &m=game.bc.monsters.arr[slot];
        if((m.id!=MonsterId::RED_LOUSE && m.id!=MonsterId::GREEN_LOUSE) || m.idx!=slot || int(m.id)+1!=kind || m.maxHp!=maximum ||
            m.curHp || m.block || m.isAlive() || m.halfDead || (!poison&&!strength) ||
            (m.hasStatus<MonsterStatus::POISON>()?m.getStatus<MonsterStatus::POISON>():0)!=poison ||
            m.strength!=strength)return false;
        if(poison)m.removeStatus<MonsterStatus::POISON>();
        if(strength){m.strength=0;m.setHasStatus<MonsterStatus::STRENGTH>(false);}
        return true;
    });
}
