struct Hold {
    BattleContext state;
    explicit Hold(const BattleContext &b):state(b){}
};
static std::uint64_t marked(const BattleContext &b) {
    auto h=position(b);
    auto add=[&](std::uint64_t v){h=(h^v)*0x100000001b3ULL;};
    add(b.monsters.arr[2].miscInfo);
    add(b.player.panacheCounter);add(b.player.retainCardsAmount);
    add(b.shuffleRng.counter);add(b.aiRng.counter);add(b.cardRandomRng.counter);
    add(b.player.cardsPlayedThisTurn);add(b.cardsDrawn);
    for(const auto &c:b.cards.exhaustPile){add(static_cast<int>(c.id));add(c.upgraded);}
    for(const auto &n:b.nightmares){add(static_cast<int>(n.first.id));add(n.first.upgraded);add(n.second);}
    return h;
}
static py::dict report(const BattleContext& b) {
    const auto &m=b.monsters.arr[2];const auto &p=b.player;
    double cult=0;int intact=0;
    for(int i=0;i<2;i++){cult+=b.monsters.arr[i].curHp;intact+=b.monsters.arr[i].curHp>0;}
    int fairy=0;for(auto z:b.potions)fairy+=z==Potion::FAIRY_POTION;
    int used=0;for(const auto &c:b.cards.exhaustPile)used+=c.id==CardId::CATALYST;
    int ghost=p.getStatus<PlayerStatus::INTANGIBLE>();
    py::dict r;r["life"]=p.curHp;r["phase"]=m.miscInfo?2:1;r["boss"]=m.curHp;
    r["fairy"]=fairy;r["poison"]=m.poison;r["strength"]=m.strength;r["cults"]=cult;r["turn"]=b.turn;
    r["retain"]=p.retainCardsAmount;r["fumes"]=p.getStatus<PlayerStatus::NOXIOUS_FUMES>();
    r["panache"]=p.getStatus<PlayerStatus::PANACHE>();r["ghost"]=ghost;r["dex"]=p.dexterity;
    r["used_catalyst"]=used;r["key"]=marked(b);r["outcome"]=static_cast<int>(b.outcome);
    return r;
}
static py::list stage(const Hold& root,int steps,int width,int variant,int samples) {
    const auto &initial=root.state;
    search::BattleScumSearcher2 enumeration(initial);
    std::vector<Branch> active(1);
    active[0].bc=std::make_unique<BattleContext>(initial);
    std::vector<Branch> finished;
    for(int turn=0;turn<steps && !active.empty();turn++) {
        std::vector<Branch> next;
        for(int depth=0;depth<27 && !active.empty();depth++) {
            std::vector<Branch> now;
            for(const auto &branch:active) {
                const auto &before=*branch.bc;search::BattleScumSearcher2::Node menu;
                if(before.inputState==InputState::CARD_SELECT) {
                    for(const auto &choice:search::Action::enumerateCardSelectActions(before))
                        if(choice.isValidAction(before)) menu.edges.push_back({choice});
                } else enumeration.enumerateActionsForNode(menu,before);
                for(const auto &edge:menu.edges) {
                    if(edge.action.getActionType()==search::ActionType::POTION &&
                        before.potions[edge.action.getSourceIdx()]==Potion::FAIRY_POTION) continue;
                    auto after=std::make_unique<BattleContext>(before);edge.action.execute(*after);
                    auto actions=branch.line;actions.push_back(edge.action);
                    auto h=marked(*after);double score=quality(*after,variant,h);
                    if(after->outcome!=Outcome::UNDECIDED){
                        double debt=(after->monsters.arr[2].miscInfo?0:320)+after->monsters.arr[2].curHp;
                        score=after->outcome==Outcome::PLAYER_VICTORY ? 1e6+after->player.curHp : -1e6-debt;
                        finished.push_back({std::move(after),std::move(actions),score,h});
                        if(finished.size()>3ULL*width)trim(finished,width);
                        continue;
                    }
                    auto &group=after->turn>before.turn?next:now;
                    group.push_back({std::move(after),std::move(actions),score,h});
                    if(group.size()>=3ULL*width)trim(group,width);
                }
            }
            trim(now,width);active=std::move(now);
        }
        trim(next,width);active=std::move(next);
    }
    for(auto &a:active)finished.push_back(std::move(a));
    trim(finished,width);
    py::list out;
    std::unordered_set<std::uint64_t> distinct;
    for(const auto &r:finished){
        if(static_cast<int>(out.size())>=samples)break;
        const auto &b=*r.bc;
        // Prevent a group of equally ranked in-hand permutations from consuming every sampled place.
        std::uint64_t coarse=std::uint64_t(b.player.curHp+1)*UINT64_C(102761)+b.monsters.arr[2].curHp;
        coarse=coarse*541+b.monsters.arr[0].curHp;coarse=coarse*541+b.monsters.arr[1].curHp;
        coarse=coarse*17+b.monsters.arr[2].poison;coarse=coarse*11+b.player.getStatus<PlayerStatus::INTANGIBLE>();
        coarse=coarse*13+b.player.getStatus<PlayerStatus::NOXIOUS_FUMES>();
        coarse=coarse*5+b.player.retainCardsAmount;coarse=coarse*17+b.nightmares.size();coarse=coarse*3+int(b.outcome);
        if(!distinct.insert(coarse).second)continue;
        py::list moves;BattleContext copy(initial);
        for(const auto &step:r.line){moves.append(py::make_tuple(marked(copy),raw(step)));step.execute(copy);}
        py::dict row=report(copy);row["moves"]=moves;row["copy"]=std::make_shared<Hold>(copy);out.append(row);
    }
    return out;
}
PYBIND11_MODULE(_r7_awakened_segments,m) {
    py::class_<Hold,std::shared_ptr<Hold>>(m,"Hold");
    m.def("initial",[](const env::Env&e){return std::make_shared<Hold>(e.bc);});
    m.def("key",[](const env::Env&e){return marked(e.bc);});
    m.def("stage",&stage);
}
