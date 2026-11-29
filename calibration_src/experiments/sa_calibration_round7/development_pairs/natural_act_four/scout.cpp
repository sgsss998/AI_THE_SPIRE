#include "game/GameContext.h"
#include <cstdlib>
#include <iostream>
#include <string>
using namespace sts;

// Evaluate only an ordinary in-game starter relic trade. The public replay
// checks the generated deck and every subsequent action before claiming a route.
int main(int argc, char** argv) {
    if (argc != 3) return 1;
    auto start=std::stoull(argv[1]); auto count=std::stoull(argv[2]);
    for (uint64_t i=0; i<count; ++i) {
        GameContext game(CharacterClass::SILENT,start+i,20);
        if (game.bossRelicPool.empty() || game.bossRelicPool.front()!=RelicId::PANDORAS_BOX) continue;
        game.chooseEventOption(3);
        if (!game.relics.has(RelicId::PANDORAS_BOX)) continue;
        std::cout << start+i;
        for (int j=0; j<game.deck.size(); ++j) std::cout << '\t' << cardNames[static_cast<int>(game.deck.cards[j].id)];
        std::cout << '\n';
    }
}
