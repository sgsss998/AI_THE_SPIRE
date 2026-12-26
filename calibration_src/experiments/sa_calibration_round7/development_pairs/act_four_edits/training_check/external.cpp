#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "sim/search/BattleScumSearcher2.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_linked_spire_edges,m){
    m.def("menu",[](const env::Env& e){
        if(!e.inBattle||e.done())throw std::invalid_argument("Expected an active battle");
        search::BattleScumSearcher2 solver(e.bc);
        search::BattleScumSearcher2::Node node;solver.enumerateActionsForNode(node,e.bc);
        py::list rows;
        for(auto& edge:node.edges){
            const auto& a=edge.action;
            if(!a.isValidAction(e.bc))throw std::invalid_argument("Search proposed an invalid edge");
            if(a.getActionType()==search::ActionType::MULTI_CARD_SELECT){
                std::vector<int> slots;for(auto index:a.getSelectedIdxs())slots.push_back(index);
                rows.append(py::make_tuple("select-and-confirm",slots));
                continue;
            }
            int raw;
            switch(a.getActionType()){
                case search::ActionType::CARD:raw=5*a.getSourceIdx()+a.getTargetIdx();break;
                case search::ActionType::POTION:raw=a.getTargetIdx()>5?75+a.getSourceIdx():50+5*a.getSourceIdx()+a.getTargetIdx();break;
                case search::ActionType::SINGLE_CARD_SELECT:raw=81+a.getSelectIdx();break;
                case search::ActionType::END_TURN:raw=80;break;
                default:throw std::invalid_argument("Unknown search action");
            }
            rows.append(py::make_tuple("native",raw));
        }
        return rows;
    });
}
