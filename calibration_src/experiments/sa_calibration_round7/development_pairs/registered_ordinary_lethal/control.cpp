#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;

PYBIND11_MODULE(_r7_ordinary_lethal_control, m) {
    m.def("counterfactual", [](env::Env &copy, int revision, int slot, bool specimen) {
        if (!copy.inBattle || copy.done() || copy.steps!=revision || slot<0 ||
                slot>=copy.bc.monsters.monsterCount) return false;
        auto &target=copy.bc.monsters.arr[slot];
        if (!target.isAlive() || target.idx!=slot || target.halfDead) return false;
        if (specimen) {
            auto &player=copy.bc.player;
            if (!player.hasRelic<RelicId::THE_SPECIMEN>()) return false;
            player.setHasRelic<RelicId::THE_SPECIMEN>(false);
        } else {
            if (target.curHp>=target.maxHp) return false;
            target.curHp=target.maxHp;
        }
        return true;
    });
    m.def("dead_enrage", [](const env::Env &e) {
        std::vector<std::array<int64_t,7>> found;
        if (!e.inBattle || e.done() || e.bc.outcome!=Outcome::UNDECIDED) return found;
        for (int i=0;i<e.bc.monsters.monsterCount;++i) {
            const auto &m=e.bc.monsters.arr[i];
            if (m.id==MonsterId::GREMLIN_NOB && m.idx==i && m.curHp==0 && !m.isAlive() && !m.halfDead && m.hasStatus<MS::ENRAGE>())
                found.push_back({i,m.maxHp,m.getStatus<MS::STRENGTH>(),m.getStatus<MS::ENRAGE>(),e.bc.turn,e.bc.player.skillsPlayedThisTurn,e.steps});
        }
        return found;
    });
    m.def("finish_skill", [](env::Env &e,const std::vector<std::array<int64_t,7>> &found) {
        if (!e.inBattle || e.done() || e.bc.outcome!=Outcome::UNDECIDED) return;
        for(auto p:found) {
            if (e.steps!=p[6]+1 || e.bc.turn!=p[4] || p[0]>=e.bc.monsters.monsterCount) continue;
            auto &m=e.bc.monsters.arr[p[0]];int skills=e.bc.player.skillsPlayedThisTurn-p[5];
            if (skills<=0 || m.id!=MonsterId::GREMLIN_NOB || m.idx!=p[0] || m.curHp!=0 || m.isAlive() || m.halfDead ||
                    m.maxHp!=p[1] || !m.hasStatus<MS::ENRAGE>() || m.getStatus<MS::ENRAGE>()!=p[3] ||
                    m.getStatus<MS::STRENGTH>()!=p[2]+skills*p[3]) continue;
            m.setStatus<MS::STRENGTH>(static_cast<int>(p[2]));
        }
    });

}
