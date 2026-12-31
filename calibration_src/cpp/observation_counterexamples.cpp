// Engine-level counterexamples, not native-game fidelity tests. Each fixture
// isolates a publicly meaningful difference omitted by upstream obs version 3.
#include <algorithm>
#include <iostream>
#include <vector>
#include <nlohmann/json.hpp>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
using nlohmann::json;

Env fixture(CardId id) {
    Env e;
    e.record = false;
    e.reset(20261118, 20, true, CharacterClass::SILENT);
    e.gc.deck = Deck();
    e.gc.deck.obtainRaw(Card(id));
    e.gc.floorNum = 1;
    e.gc.curRoom = Room::MONSTER;
    e.gc.screenState = ScreenState::BATTLE;
    e.bc = BattleContext();
    e.bc.init(e.gc, MonsterEncounter::CULTIST);
    e.inBattle = true;
    e.bc.monsters.arr[0].curHp = 200;
    e.bc.monsters.arr[0].maxHp = 200;
    return e;
}

std::vector<float> obs(const Env &e) {
    std::vector<float> o(OBS_SIZE);
    e.observe(o.data());
    return o;
}

bool equalMask(const Env &a, const Env &b) {
    std::uint8_t ma[N_ACTIONS], mb[N_ACTIONS];
    a.mask(ma); b.mask(mb);
    return std::equal(ma, ma + N_ACTIONS, mb);
}

json damageCase(const char *name, Env a, Env b, const char *field, int va, int vb) {
    const auto beforeA = obs(a), beforeB = obs(b);
    const bool masksEqual = equalMask(a,b);
    const int hpA = a.bc.monsters.arr[0].curHp, hpB = b.bc.monsters.arr[0].curHp;
    const bool stepA = a.step(ACT_PLAY), stepB = b.step(ACT_PLAY);
    const int da = hpA - a.bc.monsters.arr[0].curHp;
    const int db = hpB - b.bc.monsters.arr[0].curHp;
    const bool missing = beforeA == beforeB && masksEqual && stepA && stepB && da != db;
    return {{"name",name},{"field",field},{"values",{va,vb}},
            {"base_observations_identical",beforeA == beforeB},
            {"masks_identical",masksEqual},{"action",ACT_PLAY},
            {"both_actions_executed",stepA && stepB},{"damage",{da,db}},
            {"omission_demonstrated",missing}};
}

int main() {
    json cases = json::array();
    json mapChecks = json::array();
    bool mapValid = true;
    for (auto seed : {5ULL, 900000ULL, 202611180001ULL, 202611180002ULL}) {
        Env e;
        e.reset(seed, 20, true, CharacterClass::SILENT);
        const auto wire = obs(e);
        bool valid = true;
        int bossEdges = 0;
        for (int y = 0; y < 15; ++y) for (int x = 0; x < 7; ++x) {
            const auto &n = e.gc.map->getNode(x,y);
            const int encoded = static_cast<int>(wire[OBS_MAP + MAP_W * (7*y+x) + 1]);
            if (y == 14) {
                valid &= encoded == (n.edgeCount > 0 ? 2 : 0);
                bossEdges += n.edgeCount;
            } else {
                valid &= encoded >= 0 && encoded <= 7;
            }
        }
        mapValid &= valid;
        mapChecks.push_back({{"seed",seed},{"safe_map_encoding",valid},{"boss_edges",bossEdges}});
    }
    {
        auto a = fixture(CardId::GLASS_KNIFE), b = a;
        a.bc.cards.hand[0].specialData = 0;
        b.bc.cards.hand[0].specialData = 2;
        cases.push_back(damageCase("glass_knife_damage",a,b,"hand.specialData",0,2));
    }
    {
        auto a = fixture(CardId::FINISHER), b = a;
        a.bc.player.attacksPlayedThisTurn = 1;
        b.bc.player.attacksPlayedThisTurn = 3;
        cases.push_back(damageCase("finisher_attack_count",a,b,"attacksPlayedThisTurn",1,3));
    }
    {
        auto a = fixture(CardId::RITUAL_DAGGER), b = a;
        a.bc.cards.hand[0].specialData = 15;
        b.bc.cards.hand[0].specialData = 24;
        cases.push_back(damageCase("ritual_dagger_damage",a,b,"hand.specialData",15,24));
    }
    {
        auto a = fixture(CardId::DEFEND_GREEN), b = a;
        CardInstance ca(CardId::STRIKE_GREEN), cb = ca;
        ca.setUniqueId(9); cb.setUniqueId(9);
        ca.freeToPlayOnce = false; cb.freeToPlayOnce = true;
        a.bc.cards.drawPile.push_back(ca);
        b.bc.cards.drawPile.push_back(cb);
        const bool same = obs(a) == obs(b) && equalMask(a,b);
        cases.push_back({{"name","forethought_free_once_in_draw"},
            {"field","draw.freeToPlayOnce"},{"values",{false,true}},
            {"base_observations_identical",same},
            {"omission_demonstrated",same},
            {"scope","attribute distinction only; future draw/execution not asserted"}});
    }
    bool all = mapValid;
    for (const auto &c : cases) all &= c.at("omission_demonstrated").get<bool>();
    std::cout << json({{"upstream_commit","482b3ef29c93746ada7d6fd0fd16885d7cc30b1f"},
        {"backend_observation_version",OBS_VERSION},{"base_width",OBS_SIZE},
        {"map_overlay","map-top-row-boss-edge-v1"},{"map_checks",mapChecks},
        {"fixture_kind","constructed engine fixtures, no native game execution"},
        {"all_expected_omissions_demonstrated",all},{"cases",cases}}).dump(2) << '\n';
    return all ? 0 : 1;
}
