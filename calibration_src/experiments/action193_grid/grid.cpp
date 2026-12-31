// Read only the current public permanent-card picker. Never inspect future RNG or hidden piles.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
namespace py = pybind11;
PYBIND11_MODULE(_public_grid193, m) {
    m.def("describe", [](const Env &env) {
        py::dict d;
        const auto &g = env.gc;
        const bool active = !env.inBattle && g.screenState == ScreenState::CARD_SELECT;
        d["active"] = active;
        if (!active) return d;
        const auto &items = g.info.toSelectCards;
        d["count"] = items.size();
        d["task"] = static_cast<int>(g.info.selectScreenType);
        d["required"] = g.info.toSelectCount;
        d["selected"] = g.info.haveSelectedCards.size();
        d["steps"] = env.steps;
        py::list rows;
        if (items.size() <= 64) {
            for (const auto &row : items) {
                rows.append(py::make_tuple(static_cast<int>(row.card.id),row.card.upgraded,row.deckIdx));
            }
        }
        d["rows"] = rows;
        return d;
    });
}
