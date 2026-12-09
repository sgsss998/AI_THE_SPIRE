#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_three_shapes_physical,m){
    m.def("read",[](const env::Env &e){
        py::dict d;if(!e.inBattle)return d;
        py::list rows;
        for(int i=0;i<e.bc.monsters.monsterCount;i++){
            auto &z=e.bc.monsters.arr[i];py::dict r;
            r["slot"]=z.idx;r["id"]=int(z.id);r["hp"]=z.curHp;r["max"]=z.maxHp;r["move"]=int(z.moveHistory[0]);r["last"]=int(z.moveHistory[1]);r["move_name"]=monsterMoveStrings[int(z.moveHistory[0])];r["last_name"]=monsterMoveStrings[int(z.moveHistory[1])];r["misc"]=z.miscInfo;r["misc2"]=z.uniquePower0;rows.append(r);
        }
        d["rows"]=rows;
        auto words=[](const Random&r){return py::make_tuple(r.seed0,r.seed1,r.counter);};
        d["ai"]=words(e.bc.aiRng);d["shuffle"]=words(e.bc.shuffleRng);d["card"]=words(e.bc.cardRandomRng);
        return d;
    });
}
