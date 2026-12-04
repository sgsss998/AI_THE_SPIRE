#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
using namespace sts;

PYBIND11_MODULE(_r7_chaos_current_card,m){
    m.def("read",[](const env::Env &e){
        if(!e.inBattle || e.done())throw std::invalid_argument("No active battle");
        const auto &b=e.bc;
        const auto &item=b.curCardQueueItem;
        return py::make_tuple(static_cast<int>(item.card.id)+1,item.card.uniqueId,item.card.upgraded,
            item.target,item.autoplay,b.cardQueue.size,b.actionQueue.size,static_cast<int>(b.inputState));
    });
}
