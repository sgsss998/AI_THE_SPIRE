"""Bind the sole original post-relic proceed to the same live inter-act command."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import retail
from . import hand_replay,potion_identity,adjudicate as original,comparison_core
from collections import Counter


def action(row,frame,engine):
    game=row["before"]["raw"]["game_state"]
    menu=game["screen_state"]
    if (row["aid"]==171 and game["screen_type"]=="CHEST" and menu.get("chest_type")=="BossChest"
            and menu.get("chest_open") is True and row["legal"]==[171] and frame.state.vector[6]==3
            and frame.policy_mask==frame.supported_actions and retail.wall.legal(frame)==[171]
            and frame.state.vector[3:5]==(game["floor"],game["act"])):
        after=row["after"]["raw"]["game_state"]
        same=("deck","gold","max_hp","relics","potions","seed","class","ascension_level","floor")
        # Comparing the same recorded original before/after prevents a different chest or a new reward
        # from masquerading as the stage transition.
        if (after["screen_type"]=="MAP" and after["act"]==game["act"]+1
                and 0<game["current_hp"]<=after["current_hp"]<=after["max_hp"] and
                all(after[k]==game[k] for k in same)):
            return 171,dict(binding="sole post-boss original input advances to the next act",
                            original_act=game["act"],observed_next_act=after["act"])
    return retail.original_action(row,frame,engine)


def compare(folder,edition):
    counts=Counter()
    def source(path,dev):
        rows,calls,meta=original.check_original(path,dev)
        return [dict(r,before=potion_identity.canonical(r["before"],counts),after=potion_identity.canonical(r["after"],counts))
                for r in rows],calls,meta
    mapping=SimpleNamespace(wall=retail.wall,make_comparator=retail.make_comparator,original_action=action,
                            inspect=_local_dependencies(retail.inspect,original_action=action))
    report=comparison_core.compare(folder,edition,False,load_original=source,hand_actions=hand_replay.hand_actions,retail=mapping)
    report["comparison_revision"]="physical-potions-and-boss-exit-v1"
    report["normalised_potion_ids"]=dict(counts)
    return report
