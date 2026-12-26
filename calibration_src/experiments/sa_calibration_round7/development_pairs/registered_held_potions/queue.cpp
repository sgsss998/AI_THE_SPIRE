#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
namespace py=pybind11;
using namespace sts;
using sts::env::Env;

static py::dict inspect(const Env& e) {
    py::dict out;
    const auto& b=e.bc;
    const auto& q=b.actionQueue;
    out["active"]=e.inBattle && !e.done();
    out["step"]=e.steps;
    out["capacity"]=q.getCapacity();out["first"]=q.front;out["next"]=q.back;out["size"]=q.size;
    std::vector<std::string> actions;
    if (e.inBattle && !e.done() && q.size>=0 && q.size<=q.getCapacity())
        for(int j=0;j<q.size;++j) actions.emplace_back(q.arr.at((q.front+j)%q.getCapacity()).target_type().name());
    out["callbacks"]=actions;
    return out;
}

static bool normalize(Env& e,int expectedStep,int slot,int wire) {
    if (!e.inBattle || e.done() || e.steps!=expectedStep) return false;
    auto& b=e.bc;auto& q=b.actionQueue;
    if (b.inputState!=InputState::CARD_SELECT || slot<0 || slot>=b.potionCapacity || static_cast<int>(b.potions[slot])+1!=wire ||
            !(b.potions[slot]==Potion::SKILL_POTION || b.potions[slot]==Potion::SWIFT_POTION)) return false;
    int cap=q.getCapacity();
    if (q.back!=cap) return false;
    if (q.front<0 || q.front>=cap || q.size<0 || q.size>=cap || (q.front+q.size)%cap!=0)
        throw std::logic_error("Inconsistent pending queue position");
    q.back=0;
    return true;
}

PYBIND11_MODULE(_r7_registered_held_potion_ring,m) {
    m.def("inspect",&inspect);
    m.def("normalize",&normalize);
}
