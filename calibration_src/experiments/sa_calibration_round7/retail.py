"""Compare every recorded decision, including retail choices the recorded player never used."""
import argparse
from collections import Counter
from dataclasses import replace
import importlib
from pathlib import Path

from experiments.sa_calibration_round4.fresh import invocations
from experiments.sa_calibration_round5.replay import original_inputs
from experiments.sa_calibration_round6 import replay as comparator
from experiments.sa_calibration_round6.reference import R4, read, sha, write
from .wall import verify as wall
from .shop import verify as shop
from .hand.ledger import bind as bind_hand
from .shop_extra.ledger import bind as bind_merchandise

HERE = Path(__file__).resolve().parent

def original_action(row,frame,engine):
    if row["before"]["raw"]["game_state"]["screen_type"]=="SHOP_SCREEN":
        from .late_shops.duplicate_potions.adapter import bind as duplicate_potion
        bound=duplicate_potion(row,frame,engine)
        if bound is not None:
            return bound
    return bind_hand(row,frame,engine) or bind_merchandise(row,frame,engine) or shop.map_input(row,frame,engine)


def inspect(frame, engine, row):
    public = set(wall.legal(frame))
    mapped, unbound, missing = set(), [], []
    map_return = row["before"]["raw"]["game_state"]["screen_type"] == "MAP"
    for native in sorted(set(row["legal"])):
        try:
            aid, detail = original_action(dict(row, aid=native),frame,engine)
        except (ValueError, KeyError, IndexError) as error:
            aid, detail = None, dict(reason=repr(error))
        if aid is None:
            unbound.append(dict(retail_action=native, evidence=detail))
        else:
            mapped.add(aid)
            if aid not in public:
                missing.append(dict(retail_action=native, model_action=aid, evidence=detail))
    # The bridge cannot enumerate a click on the selected card. The original input
    # trace in retail_deselect_order193 verifies this operation on the same UI.
    selected_clicks = []
    game = row["before"]["raw"]["game_state"]
    if game["screen_type"] == "HAND_SELECT":
        for aid in sorted(public-mapped):
            if 179 <= aid < 189 and (bound := bind_hand(dict(row,aid=aid),frame,engine)):
                selected_clicks.append(bound[1])
                mapped.add(aid)
    unmatched = sorted(public-mapped)
    omitted_return = bool(map_return and any(x["retail_action"]==176 for x in missing))
    if omitted_return:
        missing = [x for x in missing if x["retail_action"] != 176]
    return dict(missing=missing, unbound=unbound, unmatched_model_actions=unmatched, map_return_only_control=omitted_return,
                declared_complete=frame.policy_mask is not None, selected_card_native_clicks=selected_clicks)


def make_comparator(sig):
    inherited = read(wall.R6/"INTERFACE.json")["state_version"]
    def compare(engine, frame, snap):
        assert frame.state.state_version == sig["state_version"]
        assert len(frame.state.vector) == sig["observation_dimension"]
        projected = replace(frame, state=replace(frame.state,state_version=inherited,vector=frame.state.vector[:3122]))
        diffs = comparator.compare(projected,engine,snap)["differences"]
        if sig["observation_dimension"] >= 3127:
            game = snap["raw"]["game_state"]
            monsters = (game.get("combat_state") or {}).get("monsters",[])
            for i,value in enumerate(frame.state.vector[3122:3127]):
                if value and (i >= len(monsters) or monsters[i]["id"] not in ("Mugger","Looter")):
                    diffs[f"purse_in_non_thief_slot_{i}"] = dict(model=value,original=0)
            if sig["observation_dimension"] >= 3152:
                event=(game.get("screen_state") or {}).get("event_id")
                if event!="Match and Keep!" and any(frame.state.vector[3127:3151]):
                    diffs["matching_table_outside_event"]=dict(model=frame.state.vector[3127:3151],original=None)
                if game["act"]!=4 and frame.state.vector[3151]:
                    diffs["facing_outside_fourth_act"]=dict(model=frame.state.vector[3151],original=0)
            if sig["observation_dimension"] >= 3168:
                for j,offset in ((0,3152),(2,3160)):
                    row=frame.state.vector[offset:offset+8]
                    if any(row) and (j>=len(monsters) or monsters[j]["id"]!="BronzeOrb"):
                        diffs[f"stasis_outside_orb_{j}"]=dict(model=row,original=None)
            if sig["observation_dimension"] >= 3173:
                dome = any(r["id"]=="Runic Dome" for r in game.get("relics",[]))
                moves = frame.state.vector[3168:3173]
                if (not dome or not game.get("combat_state")) and any(moves):
                    diffs["pending_moves_outside_runic_dome_battle"]=dict(model=moves,original=[0]*5)
        if diffs.get("next_x")=={"model":[0],"original":[]} and shop.boss_entry(frame,engine,snap):
            del diffs["next_x"]
        cards = shop.combat_card_offer(frame,engine,snap)
        if cards is not None and diffs.get("offered_cards")=={"model":None,"original":cards}:
            del diffs["offered_cards"]
            if diffs.get("page")=={"model":9,"original":10}:
                del diffs["page"]
        return diffs
    return compare


def run(edition, cohort):
    module = importlib.import_module(edition)
    sig = module.interface_signature().metadata()
    if cohort == "r6-natural":
        journal, calls, _ = wall.loaded()
        path = wall.R6/"fresh/ACTIONS.jsonl"
    else:
        journal, calls = original_inputs(), invocations.captures()
        path = R4/"fresh/ACTIONS.jsonl"
    seed = journal[0]["before"]["raw"]["game_state"]["seed"] % (1 << 64)
    compare = make_comparator(sig)
    result, _ = wall.retail_replay(journal, calls, seed=seed, session_factory=module.make_session,
        engine_factory=module.make_engine, compare_frame=compare, inspect_before=inspect,map_input=original_action)
    counts = Counter()
    first = {}
    for row in result["rows"]:
        check = row["action_review"]
        for key in ("missing","unbound","unmatched_model_actions"):
            if check[key]:
                counts[key]+=1
                first.setdefault(key,dict(input=row["index"],floor=row["floor"],page=row["page"],evidence=check[key]))
        counts["map_return_display_difference"] += int(check["map_return_only_control"])
        counts["selected_card_click_supplemented_from_original"] += int(bool(check["selected_card_native_clicks"]))
        counts["compared"]+=1
        counts["all_choices_bound_and_equal"]+=int(not any(check[k] for k in ("missing","unbound","unmatched_model_actions")))
    result.update(edition=edition,interface=sig,seed=seed,development_replay=True,
                  journal_sha256=sha(path),menu_counts=dict(counts),first_menu_findings=first)
    folder = HERE/"retail"/sig["state_sha256"]
    write(folder/(cohort+".json"),result)
    print(cohort,result["completed_inputs"],result["total_original_inputs"],counts,
          "first_content",result["first_substantive_difference"],"stop",result["stop"],flush=True)

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cohort",choices=("r4-natural","r6-natural"))
    parser.add_argument("--edition",default="experiments.sa_calibration_round7.combined")
    args=parser.parse_args()
    run(args.edition,args.cohort)
