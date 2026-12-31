static std::uint64_t detailed(const BattleContext& b){
    auto hash=position(b);
    auto mix=[&](std::uint64_t val){hash=(hash^val)*UINT64_C(0x100000001b3);};
    mix(b.player.cardsPlayedThisTurn);mix(b.player.panacheCounter);mix(b.player.attacksPlayedThisTurn);
    mix(b.shuffleRng.seed0);mix(b.shuffleRng.seed1);mix(b.cardRandomRng.seed0);mix(b.aiRng.seed0);
    for(int i=0;i<b.monsters.monsterCount;i++)mix(b.monsters.arr[i].getStatus<MonsterStatus::ARTIFACT>());
    for(int i=0;i<b.cards.cardsInHand;i++)mix(b.cards.hand[i].uniqueId);
    for(const auto& c:b.cards.exhaustPile){mix(c.uniqueId);mix(c.specialData);}
    for(const auto& c:b.cards.discardPile)mix(c.uniqueId);
    for(const auto& c:b.cards.drawPile)mix(c.uniqueId);
    return hash;
}
struct FirstTurn {
    int budget,turn,leaves=0,survived=0,best=-100000;
    bool capped=false;
    search::BattleScumSearcher2 enumeration;
    std::unordered_set<std::uint64_t> visited;
    std::vector<search::Action> current,bestLine;
    FirstTurn(const BattleContext& start,int limit):budget(limit),turn(start.turn),enumeration(start){}
    void visit(const BattleContext& b){
        if(current.size()>37 || visited.size()>=static_cast<size_t>(budget)){capped=true;return;}
        if(!visited.insert(detailed(b)).second)return;
        if(b.outcome!=Outcome::UNDECIDED || b.turn>turn){
            ++leaves;
            int hp=b.player.curHp;
            if(hp>0)++survived;
            int value=hp*1000-b.monsters.arr[0].curHp-b.monsters.arr[1].curHp;
            if(value>best){best=value;bestLine=current;}
            return;
        }
        search::BattleScumSearcher2::Node menu;
        if(b.inputState==InputState::CARD_SELECT){
            for(const auto& a:search::Action::enumerateCardSelectActions(b))
                if(a.isValidAction(b))menu.edges.push_back({a});
        }else enumeration.enumerateActionsForNode(menu,b);
        for(const auto& edge:menu.edges){
            if(visited.size()>=static_cast<size_t>(budget)){capped=true;return;}
            BattleContext next(b);edge.action.execute(next);current.push_back(edge.action);
            visit(next);current.pop_back();
        }
    }
};
PYBIND11_MODULE(_r7_three_keys_first_turn,m){
    m.def("key",[](const sts::env::Env& e){return detailed(e.bc);});
    m.def("search",[](const sts::env::Env& e,int limit){
        FirstTurn scan(e.bc,limit);scan.visit(e.bc);
        py::dict report;report["positions"]=scan.visited.size();report["clipped"]=scan.capped;
        report["ends"]=scan.leaves;report["survived"]=scan.survived;
        py::list moves;auto b=e.bc;
        for(const auto& a:scan.bestLine){moves.append(py::make_tuple(detailed(b),raw(a)));a.execute(b);}
        report["moves"]=moves;report["hp"]=b.player.curHp;report["turn"]=b.turn;
        return report;
    });
}
