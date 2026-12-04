#include <pybind11/pybind11.h>
#include <cstring>
#include <type_traits>
#include "env/Env.h"

using namespace sts;
PYBIND11_MODULE(_r7_explosion_counter, m) {
    m.def("same_streams", [](const env::Env& left, const env::Env& right) {
        const auto& a = left.bc;
        const auto& b = right.bc;
        auto equal = [](const Random& x, const Random& y) {
            return x.seed0 == y.seed0 && x.seed1 == y.seed1 && x.counter == y.counter;
        };
        static_assert(std::has_unique_object_representations<java::Random>::value, "Java random layout changed");
        return equal(a.aiRng,b.aiRng) && equal(a.cardRandomRng,b.cardRandomRng) &&
               equal(a.miscRng,b.miscRng) && equal(a.monsterHpRng,b.monsterHpRng) &&
               equal(a.potionRng,b.potionRng) && equal(a.shuffleRng,b.shuffleRng) &&
               equal(a.cardRng,b.cardRng) && !std::memcmp(&a.collectionsRng,&b.collectionsRng,sizeof(java::Random));
    });
    m.def("without_blast", [](const env::Env& original, env::Env& copy, int slot, int stacks) {
        if (&original == &copy || !original.inBattle || !copy.inBattle ||
            slot < 0 || slot >= copy.bc.monsters.monsterCount || stacks <= 0)
            throw std::invalid_argument("Independent active battle clone required");
        auto& monster = copy.bc.monsters.arr[slot];
        const auto& source = original.bc.monsters.arr[slot];
        if (!monster.isAlive() || monster.id != source.id || monster.curHp != source.curHp ||
            !monster.hasStatus<MonsterStatus::CORPSE_EXPLOSION>() ||
            monster.getStatus<MonsterStatus::CORPSE_EXPLOSION>() != stacks)
            throw std::invalid_argument("Physical corpse-explosion owner changed");
        monster.removeStatus<MonsterStatus::CORPSE_EXPLOSION>();
    });
}
