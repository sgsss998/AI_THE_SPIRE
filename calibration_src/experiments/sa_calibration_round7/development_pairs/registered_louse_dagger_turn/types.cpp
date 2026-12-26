#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "combat/Actions.h"
namespace py=pybind11;
using namespace sts;
PYBIND11_MODULE(_r7_picker_queue_inspection,m) {
    m.def("read",[](const env::Env &env,int slot,int amount) {
        const auto &src=env.bc;const auto &target=src.monsters.arr[slot];
        auto kind=Actions::MonsterGainBlock(slot,amount);
        py::dict out;out["reference"]=kind.actFunc.target_type().name();out["physical"]=py::make_tuple(
            slot,target.idx,int(target.id),target.isAlive(),target.hasStatus<MS::CURL_UP>(),bool(env.inBattle),bool(env.done()));
        py::list q;
        for(int i=0;i<src.actionQueue.size;++i){
            auto fn=src.actionQueue.arr[(src.actionQueue.front+i)%src.actionQueue.getCapacity()];
            auto trial=src;fn(trial);
            q.append(py::make_tuple(fn.target_type().name(),trial.monsters.arr[slot].block-target.block));
        }
        out["queue"]=q;
        return out;
    });
}
