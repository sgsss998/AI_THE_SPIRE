"""Verify the published pilot and candidate evidence without a game installation."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip
import json

root = Path(__file__).resolve().parent
def read(name):
    return json.loads((root/name).read_bytes())

result = read("pilot/RESULT.json")
manifest = root/"pilot/manifest.json"
assert sha256(manifest.read_bytes()).hexdigest() == result["manifest_sha256"]
jobs = json.loads(manifest.read_bytes())["jobs"]
episodes = []
for name, digest in sorted(result["shards"].items()):
    data = (root/"pilot"/name).read_bytes()
    assert sha256(data).hexdigest() == digest
    episodes.extend(json.loads(s) for s in gzip.decompress(data).splitlines())
assert len(episodes) == len({r["seed"] for r in episodes}) == 200
assert [(j["seed"],j["strategy"]) for j in jobs] == [(r["seed"],r["strategy"]) for r in episodes]
assert Counter(r["reason"] for r in episodes) == result["outcomes"]
assert all(r["determinism"]["matched"] is True for r in episodes)
assert sum(len(r["actions"]) for r in episodes) == 16755
triage = read("pilot/TRIAGE.json")
assert triage["counts"]["natural"] == 70 and triage["counts"]["natural_with_issue"] == 63
assert triage["counts"]["unfinished"] == 130
discovery = read("discovery.json")
assert discovery["policies"] == {"fixed":4000,"survival":4000,"explore":2000}
wall = read("wall/RESULT.json")
assert wall["retail"]["completed_inputs"] == wall["retail"]["total_original_inputs"] == 120
assert wall["retail"]["first_substantive_difference"] is None and wall["retail"]["stop"] is None
assert len(wall["wall"]["grid_uuids"]) == len(wall["wall"]["positions_zero_based"]) == 14
assert wall["wall"]["chosen_uuid"] not in wall["wall"]["remaining_deck_uuids"]
assert wall["wall"]["deck_counts"] == [15,15,14]
for version, count in [("R6",1),("R7",0)]:
    checks = read(f"oracles/{version}.json")
    assert checks["historical_bugs_caught"] == 3 and checks["candidate_issues"] == count
fixed = read("wall-regression/RESULT.json")
archive = (root/"wall-regression/games.jsonl.gz").read_bytes()
assert sha256(archive).hexdigest() == fixed["archive_sha256"]
games = [json.loads(line) for line in gzip.decompress(archive).splitlines()]
assert len(games) == len({r["seed"] for r in games}) == 704
assert Counter(r["reason"] for r in games) == {"loss":376,"unsupported":328}
assert sum(r["reason"]=="loss" and r["previous"]=="unsupported" for r in games) == 4
assert all(r["reason"]=="loss" for r in games if r["previous"]=="loss")
for name,n,m in [("r4-natural",339,310),("r6-natural",120,119)]:
    record = json.loads(gzip.decompress((root/"menus"/(name+".json.gz")).read_bytes()))
    assert record["total_original_inputs"] == record["completed_inputs"] == n and record["stop"] is None
    assert record["menu_counts"]["all_choices_bound_and_equal"] == m
deep = read("deep/REWARD_CANDIDATE.json")["act2_same_fight"]
assert len(deep["simulated_commands"]) == deep["real_commands"] == 30
assert deep["first_difference"] is None
print("Verified 200 pilot seeds, 704 fixed games, both retail runs (120 and 339 inputs), 30 Act II inputs and three regression oracles.")

for subset, losses in (("combined-regression",397),("choices-regression",405),("battle-regression",416)):
    fixed = read(subset+"/RESULT.json")
    payload = (root/subset/"games.jsonl.gz").read_bytes()
    assert sha256(payload).hexdigest()==fixed["archive_sha256"]
    games = [json.loads(line) for line in gzip.decompress(payload).splitlines()]
    assert len(games)==len({g["seed"] for g in games})==704
    assert Counter(g["reason"] for g in games)==fixed["summary"]["outcomes"]
    assert sum(g["reason"]=="loss" for g in games)==losses
assert fixed["summary"]["outcomes"]=={"loss":416,"unsupported":283,"endpoint_error":3,"cap":2}
assert len(fixed["newly_natural_end"])==119 and len(fixed["lost_natural_end"])==75
for name,count,matches in (("r4-natural",339,331),("r6-natural",120,120)):
    evidence=json.loads(gzip.decompress((root/"decisions-menus"/(name+".json.gz")).read_bytes()))
    assert evidence["interface"]["observation_dimension"]==3127
    assert evidence["stop"] is evidence["first_substantive_difference"] is None
    assert evidence["completed_inputs"]==evidence["total_original_inputs"]==count
    assert evidence["menu_counts"]["all_choices_bound_and_equal"]==matches
purses=read("death_family/thief_rewards/RESULT.json")
pair=purses["same_state_collision"]
assert pair["original_rewards"]==[60,15] and pair["swapped_rewards"]==[40,15]
assert len(purses["single_thief_original_game"]["records"])==21
continuation=read("death_family/thief_rewards/CONTINUATION.json")
assert continuation["real_inputs"]==30 and continuation["first_real_difference"] is None
forward=continuation["simulator_only_continuation"]
assert len(forward["actions"])==62 and forward["kernel_end_floor"]==20 and forward["reason"]=="loss"
print("Verified the S3127 counterexample, both original-game action comparisons, continued Act II and three 704-game releases.")

for name,total in (("decisions-regression",413),("event-grid-regression",508),("transactions-regression",519)):
    report=read(name+"/RESULT.json")
    packed=(root/name/"games.jsonl.gz").read_bytes()
    assert sha256(packed).hexdigest()==report["archive_sha256"]
    games=[json.loads(line) for line in gzip.decompress(packed).splitlines()]
    assert len({g["seed"] for g in games})==704
    assert Counter(g["reason"] for g in games)==report["summary"]["outcomes"] and report["summary"]["outcomes"]["loss"]==total
for name,n in (("battle-regression",75),("decisions-regression",79),("transactions-regression",36)):
    cases=read(name+"/FORMER_TERMINALS.json")["checked"]
    assert len(cases)==n==sum(bool(c["earlier_terminal_reached"]) for c in cases)
paired=read("paired-old-pilot/RESULT.json")
assert Counter(x["status"] for x in paired["records"])=={"same_natural_loss":70,"old_stop_has_choices":93,"still_no_choices":36,"candidate_natural_loss":1}
for name,n,complete in (("r4-natural",339,337),("r6-natural",120,120)):
    study=json.loads(gzip.decompress((root/"transactions-menus"/(name+".json.gz")).read_bytes()))
    assert study["completed_inputs"]==study["total_original_inputs"]==n and study["first_substantive_difference"] is None
    assert study["menu_counts"]["all_choices_bound_and_equal"]==complete
registry=read("coverage/REGISTER.json")
assert len(registry["previous"])==43 and registry["updated_questions"]==9
for witness in [*(r["r7"] for r in registry["previous"] if r["r7"]),*registry["new_questions"]]:
    assert sha256((root/witness["evidence"]).read_bytes()).hexdigest()==witness["sha256"]
ink=read("ink_bottle/RESULT.json")
assert len(ink["cases"])==14 and ink["top_predictions"]==12 and ink["reshuffle_triggers"]==1
print("Verified releases five through seven, paired pilot paths, the S/A register and the original Ink Bottle observations.")

discovery = root / "discovery-r6"
result = read("discovery-r6/RESULT.json")
triage = read("discovery-r6/TRIAGE.json")
manifest = read("discovery-r6/manifest.json")
assert sha256((discovery/"manifest.json").read_bytes()).hexdigest() == result["manifest_sha256"] == read("discovery.json")["manifest_sha256"]
for name, digest in manifest["environment"]["runner_sources"].items():
    assert sha256((discovery/"runner"/name).read_bytes()).hexdigest() == digest
jobs = manifest["jobs"]
assert len(jobs) == len({j["seed"] for j in jobs}) == 10000
assert {j["seed"] for j in jobs}.isdisjoint(j["seed"] for j in read("pilot/manifest.json")["jobs"])
outcomes, strategies, stages = Counter(), Counter(), Counter()
index = clean = decisions = 0
for name, digest in sorted(result["shards"].items()):
    payload = (discovery/name).read_bytes()
    assert sha256(payload).hexdigest() == digest
    lines = gzip.decompress(payload).splitlines()
    assert len(lines) == 100
    for line in lines:
        row = json.loads(line)
        job = jobs[index]
        assert (job["index"], job["seed"], job["strategy"]) == (index, row["seed"], row["strategy"])
        assert row["determinism"]["checked"] and row["determinism"]["matched"]
        assert row["determinism"]["repeat_trace_sha256"] == row["trace_sha256"]
        outcomes[row["reason"]] += 1
        strategies[row["strategy"]] += 1
        stages.update({x.split("/")[0] for x in row["scene_counts"]} & {"act1","act2","act3","act4"})
        decisions += len(row["actions"])
        if row["reason"] == "loss" and not (row["first_issue"] or row["incomplete_action_sets"] or row["action_gap_counts"] or row["semantic_counts"]):
            clean += 1
        index += 1
assert index == result["completed"] == triage["deterministic_matches"] == 10000
assert outcomes == result["outcomes"] == {"loss":3693,"unsupported":6299,"endpoint_error":7,"step_error":1}
assert strategies == result["strategies"] == {"fixed":4000,"survival":4000,"explore":2000}
assert clean == triage["counts"]["natural_clean"] == 351
assert decisions == triage["decisions"] == result["actions"] == 802939
assert stages == triage["reached_by_act"] == {"act1":10000}
print("Verified all 10,000 R6 discovery games, both traces per seed, 802,939 decisions and 351 clean natural endings.")

for folder,losses in (("physical-rewards-regression",625),("board-and-campfire-regression",637),("physical-board-and-facing-regression",637)):
    rep=read(folder+"/RESULT.json")
    archive=(root/folder/"games.jsonl.gz").read_bytes()
    assert sha256(archive).hexdigest()==rep["archive_sha256"]
    cases=[json.loads(line) for line in gzip.decompress(archive).splitlines()]
    assert len(cases)==len({c["seed"] for c in cases})==704
    assert Counter(c["reason"] for c in cases)==rep["summary"]["outcomes"] and rep["summary"]["outcomes"]["loss"]==losses
collision=read("oracles/PHYSICAL_COLLISIONS.json")
assert collision["interface"]["observation_dimension"]==3152 and collision["board_changes"]==[3127,3129]
assert len(set(collision["first_flip"]))==2 and collision["pincer_endings"]==[{"hp":0,"done":True},{"hp":19,"done":False}]
for path,key in (("match_board/RESULT.json","actual_board"),("deep_state/RESULT.json","original_game_damage")):
    assert sha256((root/path).read_bytes()).hexdigest()==collision[key]
assert len(read("match_board/RESULT.json")["actual_cells"])==12
assert len(read("development-replay-pilot-v10/CONFIRM.json")["cases"])==23
for boss,count,actions,frames,checks,raw_diffs,decoded_diffs in (
        ("guardian",316,59,334,6306,23,23),("slime-boss",244,36,262,4776,60,22)):
    base=root/"boss-replays"/boss
    summary=json.loads((base/"RESULT.json").read_bytes())
    route=json.loads(gzip.decompress((base/"ROUTE.json.gz").read_bytes()))
    assert summary["matched_inputs"]==len(route["actions"])==count and len(route["boss_actions"])==actions
    assert route["terminal"]["matched"] and route["stop"] is None
    for report,total in (("AUDIT.json.gz",raw_diffs),("DECODED.json.gz",decoded_diffs)):
        data=json.loads(gzip.decompress((base/report).read_bytes()))
        assert data["signature"]==route["signature"]==summary["signature"]
        assert len(data["records"])==frames and sum(len(x["compared"]) for x in data["records"])==checks
        assert sum(len(x["differences"]) for x in data["records"])==total
    assert summary["decoded_groups"]["pre-action"]["different"]=={"map_xy":1}
print("Verified S3152, two prior observation collisions, two archived boss runs and 23 survival-policy loops.")

for name, count, natural, clean in (("replay-pilot-v14",200,162,56),("discovery-300-v14",300,232,68)):
    result = read(name+"/RESULT.json")
    jobs = read(name+"/manifest.json")["jobs"]
    replayed = []
    for file, digest in sorted(result["shards"].items()):
        archive = (root/name/file).read_bytes()
        assert sha256(archive).hexdigest()==digest
        replayed.extend(map(json.loads,gzip.decompress(archive).splitlines()))
    assert len(jobs)==len(replayed)==count
    assert [(j["seed"],j["strategy"]) for j in jobs]==[(j["seed"],j["strategy"]) for j in replayed]
    assert sum(r["reason"]=="loss" for r in replayed)==natural
    assert all(r["determinism"]["matched"] and r["determinism"]["repeat_trace_sha256"]==r["trace_sha256"] for r in replayed)
    assert read(name+"/TRIAGE.json")["counts"]["natural_clean"]==clean

result = read("v15-regression/RESULT.json")
blob = (root/"v15-regression/games.jsonl.gz").read_bytes()
assert sha256(blob).hexdigest()==result["archive_sha256"]
assert Counter(json.loads(row)["reason"] for row in gzip.decompress(blob).splitlines())=={"loss":665,"unsupported":35,"cap":4}
assert [r["outcome"] for r in read("v15-regression/CONTINUED_CAPS.json")["cases"]]==["loss"]*4
fight = read("deep_state/fights/RESULT.json")
assert fight["totals"]==dict(cases=35,endings=35,frames=213,field_groups=2769,differing_field_groups=0,differences={})
gremlin = read("deep_state/gremlin_leader/RESULT.json")
assert len(gremlin["legal"])==17 and [r["damage"] for r in gremlin["target_branches"]]==[9,9,9]
natural = read("deep_state/gremlin_leader/NATURAL.json")
assert natural["end"]["done"] and natural["peak"]==23 and natural["independent_replay"] and len(natural["actions"])==303
print("Verified v15, 500 paired development episodes, Act II targets and the 35 directed Act IV fights.")

newer = read("v23-regression/RESULT.json")
archive = (root/"v23-regression/games.jsonl.gz").read_bytes()
assert sha256(archive).hexdigest() == newer["archive_sha256"]
games = [json.loads(line) for line in gzip.decompress(archive).splitlines()]
assert len(games) == len({g["seed"] for g in games}) == 704
assert Counter(g["reason"] for g in games) == {"loss":698, "cap":5, "unsupported":1}
assert [(g["seed"],g["page"],g["engine_floor"]) for g in games if g["reason"]=="unsupported"] == [(3000044,"SETUP_HAND",12)]
assert sum(g["reason"]=="loss" and bool(g["incomplete_action_sets"]) for g in games) == 462
extended = read("v23-regression/CONTINUED_CAPS.json")
assert extended["original_archive_sha256"] == newer["archive_sha256"]
assert {g["seed"] for g in games if g["reason"]=="cap"} == {x["seed"] for x in extended["cases"] if x["outcome"]=="loss"}
counts = read("discovery-300-v21/TRIAGE.json")["counts"]
assert counts["natural"] == 272 and counts["natural_clean"] == 88
draw = read("combat_edges/campaign_stops/skills/DRAW_LINKS.json")
assert len(draw["rows"]) == 32 and sum(len(x["menu"]) for x in draw["rows"]) == 107
assert draw["control"]["first"] == [12,11] and draw["control"]["swapped"] == [11,12]
shop = read("shop_orrery/TRANSACTIONS.json")["branches"]
assert len(shop) == 19 and all(x["gold_after_second_purchase"]==3 for x in shop)
rest = read("reward_family/REST_RECEIPTS.json")["cases"]
assert {(x["drop"],x["choice"]) for x in rest if x["hp"]==52 and x["map"]} == {(d,a) for d in (True,False) for a in (110,111,112,177)}
for path, peak in (("deep_state/gremlin_summons/floor30.json",30),("deep_state/natural/development8/5049924155733480102-v23.json",21)):
    route = read(path)
    assert route["peak"] == peak and route["reason"] == "loss" and route["end"]["hp"] == 0 and route["independent_replay"]
print("Verified 703 natural endings, the remaining floor-12 stop, 107 physical draw choices, 19 shop branches and eight campfire outcomes.")

v27=read("v27-regression/RESULT.json")
archive=(root/"v27-regression/games.jsonl.gz").read_bytes()
assert sha256(archive).hexdigest()==v27["archive_sha256"]
games=[json.loads(line) for line in gzip.decompress(archive).splitlines()]
assert len(games)==len({g["seed"] for g in games})==704
assert Counter(g["reason"] for g in games)=={"loss":694,"cap":8,"unsupported":2}
assert {(g["seed"],g["engine_floor"]) for g in games if g["reason"]=="unsupported"}=={(1000019,13),(6000014,9)}
ext=read("v27-regression/CONTINUED_CAPS.json")
assert ext["original_archive_sha256"]==v27["archive_sha256"]
assert {c["seed"] for c in ext["cases"] if c["outcome"]=="loss"}=={g["seed"] for g in games if g["reason"]=="cap"}
assert sum(g["reason"]=="loss" and bool(g["incomplete_action_sets"]) for g in games)==316
triage=read("discovery-300-v25/TRIAGE.json")
assert (triage["counts"]["natural"],triage["counts"]["natural_clean"],triage["deterministic_matches"])==(278,125,300)
belts=read("reward_family/BELT_RECEIPTS.json")
assert belts["physical_menus"]==129 and len(belts["cases"])==146 and all(c["exited"] for c in belts["cases"])
grid=read("grid_controls/RESULT.json")
assert grid["summary"]["previous"]==grid["summary"]["matched"]==170 and grid["summary"]["complete"]==145
orb=read("deep_state/bronze_boss/PUBLIC_STASIS.json")
assert orb["interface"]["observation_dimension"]==3168 and orb["interface"]["actions"]==193 and orb["prior_equal"] and orb["masks_equal"]
assert orb["terminal"] and orb["route_length"]==626 and orb["action"]==36
assert orb["returned_cards"]==[["A Thousand Cuts",0],["Discovery",0]] and min(orb["different_indices"])>=3152
assert sha256((root/"deep_state/bronze_boss/RETAIL_STASIS.json").read_bytes()).hexdigest()==orb["native"]
assert len(read("deep_state/bronze_boss/RETAIL_STASIS.json")["cases"])==4
print("Verified v27 development, original selection screens, and a concrete S3168 observation collision through the floor-33 boss.")

background=read("background_native/KNOWN_SUMMARY.json")
assert background["status"]=="natural_end" and background["first_difference"]=={} and background["current"]["current_hp"]==0
assert background["verified_steps"]==len(background["records"])==120
assert sum(r["compared"] for r in background["records"])==background["total_compared_groups"]==2156
first=read("background_native/INCIDENTAL.json")
assert first["index"]==10 and first["states"]["observed"]["monster_hp"][0]-first["states"]["expected"]["monster_hp"][0]==6
for name,clean,unfinished in (("discovery-300-v27-confirm",153,22),("discovery-300-v29",157,16)):
    audit=read(name+"/TRIAGE.json")
    assert audit["counts"]["natural_clean"]==clean and audit["counts"]["unfinished"]==unfinished
    assert audit["deterministic_matches"]==audit["episodes"]==300
fire=read("grid_controls/BONFIRE.json")
assert len(fire["prior_menu"])==10 and len({r["permanent_position"] for r in fire["branches"]})==14
assert {r["card"]:r["hp_after"][0] for r in fire["branches"] if r["card"] in ("Choke","Sucker Punch")}=={"Choke":66,"Sucker Punch":63}
assert sum(len(row["routes"]) for row in read("reward_carry/RESULT.json"))==17
assert sum(len(row["routes"]) for row in read("reward_carry/GREEN.json"))==12
assert read("oracles/city-claims.json")["candidate_issues"]==0
print("Verified the 120-step original game, the other game's first input discrepancy, development cohorts and individual Bonfire sacrifices.")

v30 = read("v30-regression/RESULT.json")
archive = (root/"v30-regression/games.jsonl.gz").read_bytes()
assert sha256(archive).hexdigest() == v30["archive_sha256"]
games = [json.loads(row) for row in gzip.decompress(archive).splitlines()]
caps = read("v30-regression/CONTINUED_CAPS.json")
assert caps["original_archive_sha256"] == v30["archive_sha256"]
assert Counter(g["reason"] for g in games) == {"loss":696, "cap":8}
assert {g["seed"] for g in games if g["reason"]=="cap"} == {c["seed"] for c in caps["cases"] if c["outcome"]=="loss"}
assert len({g["seed"] for g in games}) == 704
assert sum(bool(g["incomplete_action_sets"]) for g in games if g["reason"]=="loss") == 315
assert read("v32-regression/RESULT.json")["summary"]["outcomes"] == {"loss":694,"cap":8,"unsupported":2}
counts = read("discovery-300-v32/TRIAGE.json")["counts"]
assert (counts["natural"],counts["natural_clean"],counts["unfinished"]) == (286,188,14)
native = read("background_native/ROUNDTRIP_R6.json")
bundle = read("background_native/PORTABLE_R6.json")
assert sha256((root/"background_native"/bundle["portable_file"]).read_bytes()).hexdigest() == bundle["portable_sha256"]
assert native["passing_in_measured_scope"] and native["paired_inputs"] == bundle["paired_inputs"] == 120
assert native["field_group_checks"] == bundle["field_group_checks"] == 2242
assert read("cursed_tome/RESULT.json")["retail_draw_cases"] == 240
print("Verified the first 704/704 natural fixed routes, the newer policy-cohort stops, the portable native recording, and 240 original Cursed Tome draws.")

dome = read("dome/RESULT.json")
assert dome["interface"]["observation_dimension"]==3173 and dome["interface"]["actions"]==193
assert dome["old_equal"] and dome["same_legal_actions"] and dome["moved_slots"]==[3169]
assert dome["selected_action"]==170 and dome["hp_before"]==59 and dome["hp_after"]==[49,59]
assert dome["source"]==sha256((root/"dome/ORIGINAL.json").read_bytes()).hexdigest()
assert read("dome/ORIGINAL.json")["native_move_counts"]=={"1":30,"4":70}
assert dome["zeroed_move_detected"] and read("oracles/hidden-enemy-moves.json")["candidate_issues"]==0
powers=read("ordinary_followup/TARGETS.json")
assert len(powers["battles"])==6 and sum(len(b["branches"]) for b in powers["battles"])==25
assert len({r["seed"] for r in powers["opening_leave"]})==14
rerun=read("background_native/R4_SUMMARY.json")
assert rerun["strict_wire"]["matched_prefix"]==9 and rerun["strict_wire"]["first_substantive_difference_step"]==10
effects=rerun["effect_replay"]
assert (effects["historical_requests"],effects["private_inputs"],effects["field_group_checks"],effects["raw_after_observations_without_differences"],effects["substantive_after_observations_matching"])==(339,341,6106,337,339)
print("Verified the hidden enemy move counterexample, 100 original rolls, 25 restored combat actions and the 339-input original-game replay.")

cohort=read("discovery-300-v34/TRIAGE.json")
assert (cohort["counts"]["natural"],cohort["counts"]["natural_clean"],cohort["counts"]["unfinished"])==(291,215,9)
assert cohort["deterministic_matches"]==300
deep=read("deep_state/endgame_search/ZERO_PREFIX.json")
directed=read("deep_state/endgame_search/route-7311000000000000003.json")
assert deep["trace"]==directed["trace"] and deep["actions"]==directed["actions"] and len(deep["actions"])==678
assert deep["independent_replay"] and deep["peak"]==37 and deep["end"]["hp"]==50
combat=read("dome/FOLLOWUP.json")
assert len(combat["cases"])==6 and sum(len(row["actual_branches"]) for row in combat["cases"])==29
pick=read("optional_transform_match/RESULT.json")
assert (pick["games"],pick["decisions"],pick["all_transform_choices"],pick["board_flip_branches"],pick["potion_discard_branches"])==(17,80,156,48,16)
print("Verified the complete stage-three development route, six combat reproductions and 156 physical transformation samples.")

cohort=read("discovery-replay-v19/TRIAGE.json")
assert (cohort["episodes"],cohort["decisions"],cohort["deterministic_matches"])==(10000,1378063,10000)
assert (cohort["counts"]["natural"],cohort["counts"]["natural_clean"],cohort["counts"]["unfinished"])==(8381,2565,1619)
baseline=read("discovery-replay-v19/RESULT.json")
for shard,digest in baseline["shards"].items():
    assert sha256((root/"discovery-replay-v19"/shard).read_bytes()).hexdigest()==digest
old_jobs=read("discovery-replay-v19/manifest.json")["jobs"]
assert len(old_jobs)==len({j["seed"] for j in old_jobs})==10000
for v,n,c in ((37,296,240),(38,298,255)):
    t=read(f"discovery-300-v{v}/TRIAGE.json")
    assert (t["counts"]["natural"],t["counts"]["natural_clean"],t["deterministic_matches"])==(n,c,300)
keys=read("deep_state/endgame_search/KEYS_PORTFOLIO.json")
assert (len(keys["actions"]),keys["peak"],keys["end"]["hp"],keys["independent_replay"])==(851,43,53,True)
assert read("oracles/V39.json")["candidate_issues"]==0
print("Verified the 10000-game development rerun, all 100 data shards, v38's paired 300 games and the floor 43 route.")

blank=read("background_native/development/random01/DIFFERENCES.json")
assert (blank["original_inputs"],blank["paired"],blank["field_group_checks"])==(187,187,3650)
assert blank["presentation_ack_indices"]==[43,95] and blank["first_field_or_action_difference"]["index"]==187
assert blank["naturally_replayed"] and not blank["passed"]
with __import__("tarfile").open(root/"background_native/development/random01/random01-portable.tar.gz","r:gz") as pack:
    get=lambda n:json.loads(pack.extractfile(n).read())
    assert get("AUTOSAVE_SEED.json")["seed_set"] is False and get("SEED.json")["seed"]==blank["seed"]
    assert sha256(pack.extractfile("COMPARISON.json").read()).hexdigest()==blank["comparison_digest"]
collision=read("selection_inventory/COLLISION_V39.json")["branches"]
drink,drop=collision["drink"],collision["discard"]
assert [drink["hp_after_confirm"],drop["hp_after_confirm"]]==[8,18]
assert all(drink["hashes"][k]==drop["hashes"][k] for k in ("v39_S3173","v39_supported_A193","v39_complete_A193"))
assert drink["hashes"]["new_S3323"]!=drop["hashes"]["new_S3323"]
h=read("selection_inventory/BELT.json")
assert (h["old_observations"],h["false_complete_before"],h["affected_cases"],h["complete_after"])==(9268,459,466,193)
assert read("oracles/V42.json")["candidate_issues"]==0
assert read("event_inventory/RESULT.json")["physical_card_branches"]==82
print("Verified a new original game, the first differing fields, the potion collision and the upgraded hand tests.")

strong=read("discovery-strong-1000-v36/TRIAGE.json")
assert (strong["episodes"],strong["decisions"],strong["counts"]["natural"],strong["counts"]["natural_clean"])==(1000,151660,927,691)
second=read("background_native/development/random02/REPORT.json")
assert (second["native_steps"],second["paired"],second["floor"],second["hp"],second["gold"])==(395,101,25,0,9)
assert second["first_difference"]["index"]==48 and not second["original_seed_set"] and not second["official_holdout"]
with __import__("tarfile").open(root/"background_native/development/random02/random02-portable.tar.gz","r:gz") as pack:
    assert sha256(pack.extractfile("ACTIONS.jsonl").read()).hexdigest()==second["trace_sha256"]
    assert sha256(pack.extractfile("COMPARISON.json").read()).hexdigest()==second["comparison_sha256"]
holdings=read("event_results/HOLDINGS.json")["results"]
assert len(holdings)==6 and all(not any(r["old_resources"]) and r["resources"][3]>0 for r in holdings)
keys=read("deep_state/endgame_search/early_keys/ZERO_PREFIX_ALL_KEYS.json")
assert keys["independent_replay"] and keys["old_prefix"]==0 and keys["seed"]==5257878323317610457
assert len(read("selection_inventory/queued_drinks/RESULT.json")["physical_use_vs_drop"])==40
print("Verified the second blank-seed original, its first missing action, six event receipts, the key run and 40 potion branches.")

again=read("background_native/development/random02/replays/v45/REVIEW.json")
assert again["natural"] and (again["original_inputs"],again["paired"],again["field_groups"])==(395,395,7061)
assert [x["index"] for x in again["acknowledgements"]]==[71,193,245,381]
assert len(again["exact_numeric_differences"])==6 and not again["all_exact_values_match"]
assert again["remaining_findings"]==[] and again["mechanisms"]["boss"]==76
full=read("background_native/development/random02/replays/v45/COMPARISON.json")
assert full["rows"][-1]["after"]=={} and full["original_inputs"]==full["checked_original_inputs"]==395
knowing=read("knowing_skull/RESULT.json")
assert knowing["seed"]==again["seed"] and knowing["original_hp"]==[15,9,2,0]
assert {z["action"] for z in knowing["branches"]}=={105,110,111,112,113}
assert read("oracles/V45.json")["candidate_issues"]==0
print("Verified the 395-input retail replay to floor 25, all four skull options, the separate UI confirmations and six exact field differences.")

tail=read("relic_switches/RESULT.json")["evidence"]
assert tail["old"]["different_fields"]==[] and tail["new"]["different_fields"]==[2771]
assert all(r["same_legal_actions"] and r["state_width"]==3323 for r in tail.values())
assert [r["resources"][0] for r in tail["new"]["after"]]==[33,0]
events=read("event_balances/RESULT.json")["cases"]
assert len({r["seed"] for r in events})==15 and all(110 in r["menu"] for r in events)
assert [r["resources_after"] for r in events if r["seed"]==2274490074875691846]==[[33,66,190]]
assert read("double_split/NATIVE_COMMANDS.json")["commands"][-1]==["6","play 1 6","potion use 0 6"]
belt=read("selection_inventory/residual_potions/ALL_466.json")
assert [belt[k] for k in ("games","old_inputs","cases","complete","still_partial")]==[72,12461,466,458,8]
assert read("selection_inventory/residual_potions/ESCAPE_TIMING.json")["while_fleeing_max_hp"]==66
assert read("oracles/V47.json")["candidate_issues"]==0
print("Verified the lethal tail collision, 15 original-rule event settlements, seventh physical monster and 466 reviewed hand decisions.")

first=read("background_native/development/random01/replays/v51/REVIEW.json")
assert first["all_exact_values_match"] and first["natural"] and first["exact_numeric_differences"]==first["remaining_findings"]==[]
assert (first["original_inputs"],first["paired"],first["field_groups"])==(187,187,3650)
assert [r["index"] for r in first["acknowledgements"]]==[43,95]
assert read("sentry_terminal/RESULT.json")["whole_game"]==first
third=read("background_native/development/random03/replays/v52/REVIEW.json")
assert third["natural"] and (third["original_inputs"],third["paired"],third["field_groups"])==(105,105,1905)
miss=third["remaining_findings"][0]
assert (miss["index"],miss["kind"],miss["evidence"][0]["evidence"]["retail_id"])==(33,"missing","Art of War")
clock=read("selection_inventory/smoke_clock/TIMED_PAIRED.json")
assert clock["ticks_checked"]==151 and clock["observed_difference_in_frames"]==4
assert clock["before_wait"]["ticks"]==147 and clock["after_wait"]["max_hp"]==71 and clock["after_wait"]["ticks"]==0
complete=read("selection_inventory/smoke_clock/ALL_466.json")
assert [complete[k] for k in ("games","steps","complete","additional")]==[72,12461,466,8]
scored=read("discovery-300-v46/TRIAGE.json")
assert scored["episodes"]==scored["deterministic_matches"]==300
assert (scored["counts"]["natural"],scored["counts"]["natural_clean"])==(299,258)
print("Verified the exact 187-input replay, the third original shop counterexample, 151 original escape ticks and 466 hand menus.")

checked=read("native_evidence/RESULT.json")
assert (checked["inputs"],checked["field_groups"],checked["sleep_phase_samples"])==(687,12616,44)
assert len(checked["tests_rejected"])==8
for i,sample in enumerate(checked["samples"],1):
    name=f"background_native/development/random0{i}/replays/timed-v54/COMPARISON.json"
    proof=read(name)
    assert sha256((Path(__file__).parent/name).read_bytes()).hexdigest()==sample["sha256"]
    assert proof["passing_in_measured_scope"] and proof["naturally_replayed"] and not proof["unbound_or_different"]
    assert proof["seed"]==sample["seed"] and proof["original_inputs"]==proof["checked_original_inputs"]==sample["inputs"]
scores=read("discovery-300-timed-v52/TRIAGE.json")
assert scores["counts"]["natural"]==scores["deterministic_matches"]==300 and scores["counts"]["natural_clean"]==293
assert read("discovery-mix-1000-v46/TRIAGE.json")["counts"]["natural"]==958
assert read("oracles/V54.json")["candidate_issues"]==0
print("Verified 687 original inputs across three natural runs, 44 sleep flags, the complete 300-game cohort and the 1,000-game mixed baseline.")

fixed = read("discovery-300-v56/TRIAGE.json")
assert fixed["counts"] == {"natural":300,"natural_clean":300}
assert (fixed["deterministic_matches"],fixed["decisions"],fixed["reached_by_act"]["act2"]) == (300,46260,1)
early = read("timed-v54-regression/RESULT.json")["summary"]
assert early["outcomes"] == {"loss":691,"unsupported":3,"cap":10}
extended = read("timed-v54-regression/CONTINUED_CAPS.json")["cases"]
assert len(extended)==10 and all(row["outcome"]=="loss" and row["new_actions"]>row["old_actions"] for row in extended)
assert read("oracles/V57.json")["candidate_issues"]==0
print("Verified all 300 clean development runs and the 10 extended historical episodes.")

choices=read("casualty_pickers/RESULT.json")["cases"]
assert [len(r["branches"]) for r in choices]==[9,4]
assert len({p["effect"]["instance"] for p in choices[0]["branches"]})==9
assert len(choices[1]["original_faces"])==3
smith=read("bonfire_colorless/smith/RESULT.json")["branches"]
assert len(smith)==49 and all(r["upgraded_exactly_one"] and r["reached_map"] for r in smith)
loot=read("conditional_loot/RESULT.json")["cases"]
assert [len(r["branches"]) for r in loot]==[7,16] and all(b["map_choices"] for r in loot for b in r["branches"])
assert read("bonfire_colorless/purity_empty/RESULT.json")["end"]["floor"]==13
print("Verified 13 potion alternatives, 49 smith targets, the empty-hand Purity run and 23 reward alternatives.")

import tarfile
fourth="background_native/development/random04/"
recording=read(fourth+"REPORT.json")
assert (recording["seed"],recording["original_seed_set"],recording["floor"],recording["hp"])==(16289822888592037007,False,16,0)
with tarfile.open(root/fourth/"random04-portable.tar.gz") as bundle:
    journal=bundle.extractfile("ACTIONS.jsonl").read()
assert len(journal.splitlines())==318 and sha256(journal).hexdigest()==recording["trace_sha256"]
proofs=[read(fourth+"replays/"+v+"/COMPARISON.json") for v in ("timed-v60","offer-v60","typed-v61","terminal-v62")]
assert [r["checked_original_inputs"] for r in proofs]==[138,288,318,318]
assert all(r["journal_sha256"]==recording["trace_sha256"] for r in proofs)
assert [r["first_problem"]["index"] for r in proofs[:-1]]==[44,44,139]
done=proofs[-1]
assert done["passing_in_measured_scope"] and done["naturally_replayed"] and done["first_problem"] is None and not done["unbound_or_different"]
assert (done["field_group_checks"],done["distinct_checked_native_states"],done["rows"][-1]["after"])==(5994,319,{})
casts=read("nested_offers/PAIRED.json")
assert not casts["issues"] and len(read("nested_offers/SIMULATOR.json"))==16
assert [[s["original_rng"][-1] for s in c["states"]] for c in casts["cases"]]==[[3,3,54,103],[3,3,49]]
assert len(read("split_objects/TERMINAL.json")["mutations"])==4 and len(read("original_offers/WRAITH.json")["native_states"])==5
assert read("timed-v59-regression/RESULT.json")["summary"]["outcomes"]=={"loss":692,"unsupported":1,"cap":11}
continued=read("timed-v59-regression/CONTINUED_CAPS.json")["cases"]
assert len(continued)==11 and all(r["outcome"]=="loss" for r in continued)
assert read("oracles/V62.json")["candidate_issues"]==0
print("Verified the fourth retail death at floor 16, 318 actual commands, both potion branches and all five final enemy positions.")

courier=read("late_shops/courier/prediction/RESULT.json")
assert courier["with_process_state_correct"]==len(courier["tests"])==24
assert sorted(map(len,courier["seed_only_results"].values()))==[4,5,6]
assert all(t["prediction"]==t["original"] and len(t["committed"])==64 for t in courier["tests"])
scores=read("discovery-mix-1000-v54/TRIAGE.json")
assert (scores["deterministic_matches"],scores["decisions"],scores["counts"]["natural"],scores["counts"]["natural_clean"])==(1000,156086,969,896)
checks=[]
for i in range(1,5):
    folder=f"development_pairs/v64/evidence/random0{i}/"
    evidence=read(folder+"EPISODE.json")
    assert evidence["episode_checks"] and evidence["natural_terminal"]=="loss" and evidence["full_repeat"]["matched"]
    assert sha256((root/folder/"COMPARISON.json").read_bytes()).hexdigest()==evidence["complete_comparison"]
    assert sha256((root/folder/"REVIEW.json").read_bytes()).hexdigest()==evidence["fields_review"]
    checks.append(evidence)
assert [sum(e[k] for e in checks) for k in ("true_inputs","original_states","field_groups")]==[1005,1009,18610]
awards=read("ordinary_rewards/RESULT.json")
assert (awards["continued"]["seed"],awards["continued"]["engine_floor"],awards["continued"]["reason"])==(4000025,11,"loss")
assert sum(len(r["branches"]) for r in awards["cases"])==11
assert read("oracles/V63.json")["candidate_issues"]==0
print("Verified 24 committed Courier predictions and four complete retail episodes on the same signed interface.")

natural=read("late_shops/courier/natural/FIRST_NATURAL.json")
assert natural["prefix_public"]==106 and natural["original_inputs_including_purchase"]==107
assert sum(natural["checked_field_counts"].values())==752 and natural["differences"]==[]
assert natural["prospective"]["predicted"]["item"]=="Eviscerate" and natural["new_stock"][0]==["Skewer",63]
assert natural["native_post_gold"]==116
matched=read("development_pairs/MATCH.json")
assert len({(t["first"],t["second"]) for t in matched["paired_tiles"]})==132
assert sum(t["matched"] for t in matched["paired_tiles"])==12 and matched["returned_to_map"]
effects=read("ordinary_pairs/EFFECTS.json")["rows"]
assert sum(len(t["branches"]) for t in effects)==28 and all(t["effects"]["counterexamples"]>=2 for t in effects)
for row in effects:
    assert row["before_actions"]==[] and sorted(t["action"] for t in row["branches"])==row["after_actions"]
assert len(read("late_shops/courier/supplies/BRANCHES.json"))==42
assert len(read("deep_state/historical_routes/current/fish/RESULT.json")["branches"])==5
assert len(read("deep_events/wheel_relics/ALLOW.json"))==60
assert all(x["continued"]["terminal"] and x["continued"]["steps"]==59 for x in read("deep_events/wheel_relics/RESULTS.json"))
for i in range(1,5):
    directory=f"development_pairs/v66/evidence/random0{i}/"
    item=read(directory+"EPISODE.json")
    assert item["true_inputs"]==checks[i-1]["true_inputs"] and item["natural_terminal"]=="loss"
    assert item["full_repeat"]["matched"] and item["episode_checks"]
    assert item["complete_comparison"]==sha256((root/directory/"COMPARISON.json").read_bytes()).hexdigest()
    assert item["fields_review"]==sha256((root/directory/"REVIEW.json").read_bytes()).hexdigest()
print("Verified the natural Courier divergence and the physical card, boss, wheel and ordinary-monster branches.")

for edition in ("physical-v66-regression", "physical-v69-regression"):
    table = read(f"{edition}/RESULT.json")
    history = root / edition / "games.jsonl.gz"
    assert sha256(history.read_bytes()).hexdigest() == table["archive_sha256"]
    with gzip.open(history,"rt") as source:
        games = [json.loads(line) for line in source]
    assert len({g["seed"] for g in games}) == len(games) == 704
    assert Counter(g["reason"] for g in games) == {"loss":693,"cap":11}
    continued = read(f"{edition}/CONTINUED_CAPS.json")
    assert continued["original_archive_sha256"] == table["archive_sha256"]
    assert {c["seed"] for c in continued["cases"] if c["outcome"]=="loss" and c["new_actions"]>c["old_actions"]} == {g["seed"] for g in games if g["reason"]=="cap"}
    holes = read(f"{edition}/PARTIAL_MENUS.json")
    assert holes["source"]==table["archive_sha256"] and len(holes["cases"])==21
    assert sum(len(c["findings"]) for c in holes["cases"])==holes["menus"]==100

for name, expected in (("discovery-late-10000-v39",(10000,9320,7745)),("discovery-mix-1000-v64",(1000,978,956)),
                       ("discovery-courier-200-v70",(200,192,192)),("discovery-courier-200-v72",(200,196,194)),
                       ("discovery-courier-200-v73",(200,199,199)),("discovery-courier-200-v74",(200,200,199))):
    folder=root/name
    totals=read(f"{name}/RESULT.json")
    assert totals["manifest_sha256"]==sha256((folder/"manifest.json").read_bytes()).hexdigest()
    jobs=read(f"{name}/manifest.json")["jobs"]
    seen=set()
    natural=clean=0
    for shard,digest in sorted(totals["shards"].items()):
        assert sha256((folder/shard).read_bytes()).hexdigest()==digest
        with gzip.open(folder/shard,"rt") as source:
            for line in source:
                game=json.loads(line); j=jobs[len(seen)]
                assert (j["seed"],j["strategy"])==(game["seed"],game["strategy"]) and j["seed"] not in seen
                seen.add(j["seed"])
                assert game["determinism"]["matched"]
                ended=game["reason"] in {"win","loss"}
                natural+=ended
                clean+=ended and not (game["first_issue"] or game["incomplete_action_sets"] or game["semantic_counts"] or game["action_gap_counts"])
                if "process_rng" in j:
                    assert game["process_rng"]["process_initial_words"]==j["process_rng"]["initial_words"]
    assert (len(seen),natural,clean)==expected

courier="late_shops/courier/training"
originals=[read(f"{courier}/originals/random0{i}/EPISODE.json") for i in range(1,5)]
assert all(r["reason"]=="loss" and r["determinism"]["matched"] and r["process_rng"]["process_initial_words"] is None for r in originals)
assert [sum(r[k] for r in originals) for k in ("original_inputs","actual_actions","native_states","state_groups")]==[1005,996,1009,18610]
sales=read(f"{courier}/SWEEP.json")
assert len(sales)==44 and len({(r["seed"],r["step"],r["slot"]) for r in sales if r["bought"] and r["episode"]["purchases"]})==44
choice=read("deep_events/distilled/RESULT.json")
assert (choice["independent_seeds"],choice["independent_original_runs"],choice["sum_decisions"],choice["total_field_comparisons"],choice["material_differences"])==(1,3,425,3576,0)
brew=read("ordinary_pairs/brew/PAIRED.json")
assert brew["ref"]==sha256((root/"ordinary_pairs/brew/ORIGINAL.json").read_bytes()).hexdigest()
assert brew["frames"][1]["grants"]==brew["frames"][2]["belt"]==["SneckoOil","SpeedPotion"]
fixed70=root/"physical-v70-regression"
fixed_jobs=read("physical-v70-regression/process-manifest.json")["jobs"]
with gzip.open(fixed70/"games.jsonl.gz","rt") as stream:
    fixed_rows=[json.loads(line) for line in stream]
assert len(fixed_rows)==len(fixed_jobs)==704
assert all(row["seed"]==job["seed"] and row["process_rng"]["process_initial_words"]==job["initial_words"]
           and row["repeat"]["matched"] for row,job in zip(fixed_rows,fixed_jobs,strict=True))
continued=read("physical-v70-regression/CONTINUED_CAPS.json")
capped={r["seed"]:r for r in fixed_rows if r["reason"]=="cap"}
assert {c["seed"] for c in continued["cases"]}==set(capped) and len(capped)==11
assert all(c["outcome"]=="loss" and c["repeat"]["matched"] and c["original_prefix_trace_sha256"]==capped[c["seed"]]["trace_sha256"] for c in continued["cases"])
assert sum(len(r["actions"]) for r in fixed_rows)+sum(len(c["remaining_actions"]) for c in continued["cases"])==98141
assert sum(r["reason"]=="loss" for r in fixed_rows)==693
assert sum(bool(r["incomplete_action_sets"]) for r in fixed_rows)==21
assert read(f"{courier}/RESTART.json")["independently_regenerated_archive_sha256"]==sha256((fixed70/"games.jsonl.gz").read_bytes()).hexdigest()
late=read("deep_state/historical_routes/current/awakened-cultists.json")
assert late["peak"]==50 and late["reason"]=="loss" and len(late["actions"])==1164
assert [r["new_hp"] for r in read("deep_state/historical_routes/current/awakened/RESULT.json")["branches"]]==[[37,0,320],[44,0,313]]
assert read("discovery-courier-200-v72/manifest.json")["jobs"] == read("discovery-courier-200-v70/manifest.json")["jobs"]
events="deep_events/v70_encounters"
aug=read(f"{events}/AUGMENT.json")["pairs"]
match=read(f"{events}/MATCH.json")["pairs"]
assert len({(row["first"],row["second"]) for row in aug})==506
assert len({(row["first"],row["second"]) for row in match})==132 and sum(r["hit"] for r in match)==20
assert all(read(f"{events}/NATIVE_{seed}.json")["status"]=="settled" for seed in (7701612588646641355,8011059893217155464,7200920478373047171))
rechecks=read("development_pairs/process-recheck-v57-v71/RESULT.json")
assert (rechecks["cases"],rechecks["repeats"],rechecks["clean"])==(43,43,33)
print("Verified three fixed regressions, four development campaigns, original transcripts, potion timings, three events and the floor-50 route.")

boss_path = "deep_state/historical_routes/current/awakened/retail"
verified = read(f"{boss_path}/VERIFIED.json")
assert verified["invalid_witnesses_rejected"] == 11 and verified["previous_stops_after"] == 2
for case, expected in (("gate", 125), ("survivor", 104)):
    raw_path = root / boss_path / case / "VANILLA.json.gz"
    archived = read(f"{boss_path}/{case}/RESULT.json")
    assert verified["cases"][case]["original_archive_sha256"] == archived["original_archive_sha256"] == sha256(raw_path.read_bytes()).hexdigest()
    assert archived["field_group_comparisons"] == expected and archived["differing_field_groups"] == 0
    assert archived["reached_second_boss"] and archived["original_acknowledgments"] == 1
    assert archived["steps"][-1]["fields"]["enemies"][0] == archived["steps"][-1]["fields"]["enemies"][1] == [["deca",265,265,0],["donu",265,265,0]]

rewards_path = "development_pairs/reward_recheck"
cleric = read(f"{rewards_path}/CLERIC_ORIGINAL.json")
model = read(f"{rewards_path}/CLERIC.json")
assert model["original"] == sha256((root/rewards_path/"CLERIC_ORIGINAL.json").read_bytes()).hexdigest()
assert len(cleric["commands"]) == 21 and cleric["fixture"] is False and cleric["status"] == "settled"
frames = cleric["grids"]
assert [f.get("sent") for f in frames] == ["choose 1","key CANCEL","choose 2","confirm","choose 0",None]
assert [f["confirm_up"] for f in frames[:4]] == [False,True,False,True]
assert frames[0]["shown"] == frames[2]["shown"] and cleric["selected"] == frames[2]["shown"][2]
assert frames[0]["shown"][1][1:] == cleric["selected"][1:] and frames[0]["shown"][1][0] != cleric["selected"][0]
assert frames[-1]["deck"] == [card for card in frames[0]["deck"] if card[0] != cleric["selected"][0]]
assert frames[-1]["screen"] == "MAP" and frames[-1]["gold"] == frames[0]["gold"] == 137 and cleric["commands"][-1]["prior"]["gold"] == 212
assert len(model["positions"]) == 12 and [r["action"] for r in model["positions"]] == list(range(110,122))
for i, row in enumerate(model["positions"]):
    card = frames[0]["shown"][i]
    assert row["card"] == card[1:] and row["remaining"] == [c[1:] for c in frames[0]["deck"] if c[0] != card[0]]
assert len(read(f"{rewards_path}/CHEST_ELITE.json")) == 13
parties = read("development_pairs/gremlin_thieves/RESULT.json")
assert [len(b["branches"]) for b in parties["branches"]] == [7,9,1]
assert all(r["end"] == "loss" and r["original_prefix_matches"] and r["repeat"]["matched"] and not r["partial"] for r in parties["full_campaign_replays"])
remaining = read("development_pairs/process-recheck-v72-v73/RESULT.json")
assert (remaining["cases"], remaining["clean"], remaining["repeats"]) == (6,5,6)
reg71 = root / "physical-v71-regression"
with gzip.open(reg71 / "games.jsonl.gz", "rt") as packed:
    rows71 = list(map(json.loads,packed))
reg = read("physical-v71-regression/RESULT.json")
assert reg["archive_sha256"] == sha256((reg71/"games.jsonl.gz").read_bytes()).hexdigest()
jobs = read("physical-v71-regression/process-manifest.json")["jobs"]
assert len(jobs) == len(rows71) == 704 and len({r["seed"] for r in rows71}) == 704
assert all(r["seed"] == j["seed"] and r["repeat"]["matched"] and r["process_rng"]["process_initial_words"] == j["initial_words"] for j,r in zip(jobs,rows71,strict=True))
extended = read("physical-v71-regression/CONTINUED_CAPS.json")
capped = {r["seed"]:r for r in rows71 if r["reason"] == "cap"}
assert len(capped) == len(extended["cases"]) == 11 and extended["original_archive_sha256"] == reg["archive_sha256"]
assert all(r["outcome"] == "loss" and r["repeat"]["matched"] and r["original_prefix_trace_sha256"] == capped[r["seed"]]["trace_sha256"] for r in extended["cases"])
assert sum(len(r["actions"]) for r in rows71) + sum(len(r["remaining_actions"]) for r in extended["cases"]) == 98168
assert sum(bool(r["incomplete_action_sets"]) for r in rows71) == 20 and not any(r["incomplete_action_sets"] for r in extended["cases"])
assert read("oracles/V73.json")["historical_bugs_caught"] == 3 and read("oracles/V73.json")["candidate_issues"] == 0
assert read("discovery-courier-200-v73/manifest.json")["jobs"] == read("discovery-courier-200-v72/manifest.json")["jobs"]
for i, n in enumerate((187,395,105,318), 1):
    recording = root / f"development_pairs/v73/originals/random0{i}"
    sample = json.loads((recording / "EPISODE.json").read_bytes())
    review = json.loads((recording / "REVIEW.json").read_bytes())
    assert sample["original_inputs"] == review["checked_original_inputs"] == n and sample["reason"] == "loss"
    assert sample["determinism"]["matched"] and review["passing_in_measured_scope"] and review["first_problem"] is None
    assert sample["compare_sha"] == sha256((recording / "COMPARISON.json").read_bytes()).hexdigest()
    assert sample["review_sha"] == sha256((recording / "REVIEW.json").read_bytes()).hexdigest()
print("Verified the Awakened One through the opening of floor 51, the Cleric's physical card choice, the ordinary death cases, and 704 signed v71 runs.")

import tarfile
fifth = root/"background_native/development/random05"
public = read("background_native/development/random05/PUBLICATION.json")
with tarfile.open(fifth/"random05-portable.tar.gz","r:gz") as archive:
    assert set(archive.getnames()) == set(public["members"]) | {"PUBLICATION.json"}
    assert all(sha256(archive.extractfile(k).read()).hexdigest() == h for k,h in public["members"].items())
    wire = list(map(json.loads,archive.extractfile("wire.jsonl")))
    assert [r["command"] for r in wire if r["command"].split()[0]=="start"] == ["start THE_SILENT 20"]
    assert json.load(archive.extractfile("AUTOSAVE_SEED.json"))["seed_set"] is False
    played = list(map(json.loads,archive.extractfile("ACTIONS.jsonl")))
    outcome = json.load(archive.extractfile("RESULT.json"))
assert outcome["status"] == "natural_terminal" and len(played) == outcome["actions"] == 211
terminal = played[-1]["after"]["raw"]["game_state"]
assert (terminal["seed"],terminal["screen_type"],terminal["floor"],terminal["current_hp"],terminal["gold"]) == (121543227943717030,"GAME_OVER",13,0,67)
opening_face = played[97]
assert opening_face["command"] == "choose 0" and opening_face["before"]["raw"]["game_state"]["choice_list"] == ["continue"]
assert opening_face["after"]["raw"]["game_state"]["choice_list"] == ["touch","trade","leave"]
old_fifth = read("development_pairs/original-random05/process_boss_and_rewards/COMPARISON.json")
assert (old_fifth["checked_original_inputs"],old_fifth["original_inputs"]) == (98,211)
assert old_fifth["rows"][97]["after"]["resources"]["original"][:3] == [66,66,35]
assert old_fifth["rows"][97]["after"]["resources"]["model"][:3] == [60,66,85]
assert all(70 in played[k]["legal"] for k in (102,103))
purge = read("development_pairs/reward_recheck/PURGE_WIRE.json")
assert purge["command"] == "key CANCEL" and purge["action"] == 173 and purge["rejected_mutations"] == 4
assert len(purge["receipt"]["restored_rows"]) == 12 and len(purge["receipt"]["unchanged_deck"]) == 13
assert purge["receipt"]["unchanged_deck"] == [c["uuid"] for c in purge["after"]["raw"]["game_state"]["deck"]]
routes = read("development_pairs/following_combat/FINAL_ROUTES.json")["rows"]
assert sorted(r["steps"] for r in routes) == [196,200,293] and all(r["reason"]=="loss" and r["checks"]["matched"] and not r["partial"] for r in routes)
assert len(read("development_pairs/following_combat/SPEED.json")["branches"]) == 15
oil = read("ordinary_pairs/snecko/MODULE.json")
source = root.parents[2]/"calibration_src/experiments/sa_calibration_round7"
for name,digest in oil["evidence"].items():
    folder = (source if Path(name).suffix in (".py",".cpp",".java") else root) / "ordinary_pairs/snecko"
    assert sha256((folder/name).read_bytes()).hexdigest() == digest
assert read("oracles/V74.json")["candidate_issues"] == 0
assert read("discovery-courier-200-v74/manifest.json")["jobs"] == read("discovery-courier-200-v73/manifest.json")["jobs"]
print("Verified the fifth random retail start, its original ending, the first material event error, and potion and split counterexamples.")

latest = "development_pairs/v76/originals"
inputs = fields = 0
state_signatures = set()
for i, n in enumerate((187,395,105,318,211),1):
    loc = root/latest/f"random0{i}"
    sample, reviewed, compared = (json.loads((loc/name).read_bytes()) for name in ("EPISODE.json","REVIEW.json","COMPARISON.json"))
    assert sample["review_sha"] == sha256((loc/"REVIEW.json").read_bytes()).hexdigest()
    assert sample["compare_sha"] == sha256((loc/"COMPARISON.json").read_bytes()).hexdigest()
    assert (sample["original_inputs"],sample["reason"],sample["determinism"]["matched"]) == (n,"loss",True)
    assert compared["naturally_replayed"] and reviewed["passing_in_measured_scope"] and reviewed["checked_original_inputs"] == n
    assert reviewed["first_problem"] is None and not compared["unbound_or_different"]
    inputs += n
    fields += sample["state_groups"]
    state_signatures.add(compared["signature"]["state_sha256"])
assert len(state_signatures) == 1 and (inputs,fields) == (1216,22493)
assert compared["journal_sha256"] == old_fifth["journal_sha256"]
assert all(not compared["rows"][i]["after"] and not compared["rows"][i]["action_review"]["missing"] for i in (97,102,103))
room = read("development_pairs/native_events/BRANCHES.json")
assert room["journal_sha256"] == old_fifth["journal_sha256"] and len(room["face_choices"]) == 3 and len(room["interlude_actions"]) == 12
assert room["adapter_sha256"] == sha256((source/"development_pairs/native_events/session.py").read_bytes()).hexdigest()
chest = read("ordinary_pairs/reward_inventory/chest/BRANCHES.json")
assert {(r["index"],r["action"]) for r in chest} == {(103,k) for k in (70,105,110,111,171)} | {(104,k) for k in (70,105,171)}
actual_bottle = read("ordinary_pairs/reward_inventory/chest/ORIGINAL_103.json")
assert actual_bottle["status"] == "settled" and actual_bottle["seed"] == terminal["seed"] and actual_bottle["prefix"] == 102
bottle, offered_again, picked = actual_bottle["receipts"]
assert bottle["sent"] == "potion use 0" and bottle["rewards"] == offered_again["rewards"]
assert [k[0] for k in offered_again["belt"]] == ["EntropicBrew","ColorlessPotion"] and picked["belt"] == offered_again["belt"]
assert picked["rewards"] == [] and picked["gold"] == 35 and picked["hp"] == picked["max"] == 80
historical = read("oracles/V76.json")
assert historical["candidate_issues"] == 0 and historical["historical_bugs_caught"] == 3
assert [(i["sequence"],i["action"]) for i in historical["restored_original_inputs"]] == [(698,171),(749,171)]
print("Verified five random original runs on one model interface, including all 211 inputs of the newest game.")

for cohort, size, clean, natural, actions in (
    ("discovery-mix-10000-v57", 10000, 8972, 9566, 1565804),
    ("discovery-courier-200-v76", 200, 198, 198, 32487),
):
    folder = root / cohort
    manifest, summary, triage = (json.loads((folder / name).read_bytes()) for name in ("manifest.json","RESULT.json","TRIAGE.json"))
    assert manifest["purpose"] != "acceptance" and len(manifest["jobs"]) == size
    assert sha256((folder / "manifest.json").read_bytes()).hexdigest() == summary["manifest_sha256"]
    assert triage["episodes"] == triage["deterministic_matches"] == size
    assert (triage["counts"]["natural_clean"],triage["counts"]["natural"],triage["decisions"]) == (clean,natural,actions)
    seen = set()
    n = 0
    for name, checksum in summary["shards"].items():
        shard = folder / name
        assert sha256(shard.read_bytes()).hexdigest() == checksum
        for row in map(json.loads,gzip.open(shard,"rt")):
            assert row["seed"] not in seen and row["determinism"]["matched"]
            seen.add(row["seed"])
            n += len(row["actions"])
    assert n == actions and seen == {j["seed"] for j in manifest["jobs"]}
assert manifest["jobs"] == read("discovery-courier-200-v74/manifest.json")["jobs"]
brew_rng = read("ordinary_pairs/reward_inventory/chest/ORIGINAL_RNG_104.json")
assert brew_rng["status"] == "settled" and brew_rng["fixture"] is False and brew_rng["prefix"] == 103
events = [line.split("\t") for line in brew_rng["potion_rng"]]
assert events[0][2:] == ["18","EntropicBrew","Potion Slot"] and ["26","EntropicBrew","ColorlessPotion"] in [r[2:] for r in events]
assert brew_rng["receipts"][-1]["belt"] == [["Potion Slot",False,False],["ColorlessPotion",False,True]]
print("Verified every trace in the 10,000-game development batch, the matched 200 games, and the second retail chest branch.")

folder = root/"physical-v76-regression"
fixed76 = json.loads((folder/"RESULT.json").read_bytes())
extra76 = json.loads((folder/"CONTINUED_CAPS.json").read_bytes())
assert sha256((folder/"games.jsonl.gz").read_bytes()).hexdigest() == fixed76["archive_sha256"] == extra76["original_archive_sha256"]
with gzip.open(folder/"games.jsonl.gz","rt") as fp:
    base76 = list(map(json.loads,fp))
assert len(base76) == fixed76["identical_full_state_repeats"] == 704
limits = {r["seed"]:r["trace_sha256"] for r in base76 if r["reason"]=="cap"}
assert len(limits) == len(extra76["cases"]) == 11 and all(r["repeat"]["matched"] for r in base76)
assert all(r["repeat"]["matched"] and r["outcome"]=="loss" and limits[r["seed"]]==r["original_prefix_trace_sha256"] for r in extra76["cases"])
assert sum(bool(r["incomplete_action_sets"]) for r in base76) == 12 and not any(r["incomplete_action_sets"] for r in extra76["cases"])
assert sum(len(r["actions"]) for r in base76)+sum(len(r["remaining_actions"]) for r in extra76["cases"]) == 98281
family = "development_pairs/discovery_mechanics"
bowl = read(f"{family}/ELITE_COMPARISON.json")
assert bowl["fields"] == 91
for name,steps in (("health",4),("card",4),("key",5)):
    actual = root/family/f"RETAIL_{name}.json"
    comparison = bowl["cases"][name]
    assert len(comparison["states"])==steps and sha256(actual.read_bytes()).hexdigest()==comparison["original"]
    raw = json.loads(actual.read_bytes())
    assert raw["status"]=="settled" and raw["seed"]==3826693790723176702 and raw["source"]==bowl["original"]
    end = raw["rows"][-1]
    assert [end["hp"],end["max_hp"],end["gold"]] == ([1,72,272] if name=="card" else [3,74,272])
    assert end["options"] == ([] if name=="key" else ["emerald_key"])
branches = read(f"{family}/ELITE_BRANCHES.json")
assert branches["signature"] == bowl["signature"] and len(branches["routes"])==10
assert (branches["continued"]["reason"],branches["continued"]["engine_floor"],len(branches["continued"]["actions"])) == ("loss",14,285)
assert branches["continued"]["determinism"]["matched"]
family = "development_pairs/discovery_boundaries"
smith = read(f"{family}/ORIGINAL.json")["rows"]
forks = read(f"{family}/BRANCHES.json")["rows"]
assert len(smith)==51 and sum(r["bottle_updated"] for r in smith)==1
for case in forks:
    refs = [r for r in smith if r["case"] == case["index"]]
    assert [(r["position"],r["native_card"]) for r in refs] == [(r["physical_position"],r["card"]) for r in case["branches"]]
print("Verified the 704 natural endings, the Singing Bowl in three original trials, and 51 individually identified campfire upgrades.")

cohort = "discovery-courier-200-v77-audited"
registration = read(f"{cohort}/manifest.json")
assert registration["jobs"] == read("discovery-courier-200-v76/manifest.json")["jobs"]
sig77 = registration["environment"]["interface"]["state_sha256"]
raw77 = read(f"{cohort}/RESULT.json")
assert raw77["max_floor"]==31 and read(f"{cohort}/TRIAGE.json")["counts"]=={"natural":200,"natural_clean":200}
rows77 = []
for name,checksum in raw77["shards"].items():
    f=root/cohort/name
    assert sha256(f.read_bytes()).hexdigest()==checksum
    rows77.extend(map(json.loads,gzip.open(f,"rt")))
assert len(rows77)==200 and sum(len(r["actions"]) for r in rows77)==32670
for record,job in zip(rows77,registration["jobs"]):
    assert record["reason"]=="loss" and not record["first_issue"] and record["determinism"]["matched"]
    assert record["seed"]==job["seed"] and record["process_rng"]["process_initial_words"]==job["process_rng"]["initial_words"]
assert any(r["created_sessions"]>1 for r in rows77)
groups=inputs=0
for i in range(1,6):
    loc=root/f"development_pairs/v77/originals/random0{i}"
    ep,comp,review=(json.loads((loc/n).read_bytes()) for n in ("EPISODE.json","COMPARISON.json","REVIEW.json"))
    assert ep["reason"]=="loss" and ep["determinism"]["matched"] and review["passing_in_measured_scope"] and review["first_problem"] is None
    assert ep["compare_sha"]==sha256((loc/"COMPARISON.json").read_bytes()).hexdigest() and comp["signature"]["state_sha256"]==sig77
    assert ep["review_sha"]==sha256((loc/"REVIEW.json").read_bytes()).hexdigest() and review["checked_original_inputs"]==ep["original_inputs"]
    inputs+=ep["original_inputs"];groups+=ep["state_groups"]
assert (inputs,groups)==(1216,22493)
cases=read("development_pairs/v77/RETAINED.json")["cases"]
assert len(cases)==13 and sum(c["after"]["reason"]=="loss" and not c["after"]["flagged"] for c in cases)==11
assert all(c["after"]["repeat"] and c["version"]==sig77 for c in cases)
tests=0
for i in (654,1073,1143,1363,1562,1585,1620):
    family="development_pairs/discovery_mechanics"
    native,start,model=(read(f"{family}/{n}_{i}.json") for n in ("RETAIL_MATCH","MATCH_START","MATCH_PAIRS"))
    assert native["status"]=="settled" and native["source"]==bowl["original"] and native["seed"]==model["job"]["seed"]
    first=next(r for r in native["rows"] if "clicked" in r)
    assert first["board"]["actual"]==start["layout"] and native["rows"][-1]["deck"]==start["deck"]+[[start["layout"][first["clicked"]],0]]
    assert {(a,b) for a,b,hit in model["pairs"]}=={(a,b) for a in range(12) for b in range(12) if a!=b}
    assert all(hit==(start["layout"][a]==start["layout"][b]) for a,b,hit in model["pairs"]) and model["exit_to_map"]
    tests+=len(model["pairs"])
assert tests==924 and read("oracles/V77.json")["candidate_issues"]==0
print("Verified 200 clean paired development games, 1,216 independent original inputs and 924 physical first-pair choices.")
group = "physical-v77-regression"
base = read(f"{group}/RESULT.json")
continued = read(f"{group}/CONTINUED_CAPS.json")
archive = root / group / "games.jsonl.gz"
assert sha256(archive.read_bytes()).hexdigest() == base["archive_sha256"] == continued["original_archive_sha256"]
games = list(map(json.loads, gzip.open(archive,"rt")))
caps = {r["seed"]:r for r in continued["cases"]}
assert len(games)==704 and len(caps)==11 and {r["seed"] for r in games if r["reason"]=="cap"}==set(caps)
assert sum(r["incomplete_action_sets"] for r in games)==17 and sum(bool(r["incomplete_action_sets"]) for r in games)==11
for game in games:
    assert game["repeat"]["matched"]
    if game["seed"] not in caps:
        assert game["reason"]=="loss"
        continue
    c=caps[game["seed"]]
    assert c["original_prefix_trace_sha256"]==game["trace_sha256"] and c["outcome"]=="loss" and c["repeat"]["matched"]
    assert c["matched_original_prefix_frames"]==len(game["actions"])+1 and c["incomplete_action_sets"]==0
assert sum(c["new_actions"]-c["old_actions"] for c in caps.values())==269

group="development_pairs/process-recheck-v57-10000-v76"
summary=read(f"{group}/RESULT.json")
rows=list(map(json.loads,gzip.open(root/group/"cases.jsonl.gz","rt")))
assert [r["job"] for r in rows]==read(f"{group}/manifest.json")["jobs"]
assert len(rows)==1028 and sum(r["after"]["repeat"] for r in rows)==1028
is_clean=lambda r: r["after"]["reason"] in ("loss","win") and not r["after"]["flagged"]
assert sum(map(is_clean,rows))==summary["clean"]==488 and len(summary["remaining"])==540
assert [r["after"] for r in rows if not is_clean(r)]==summary["remaining"]

group="discovery-courier-200-v78"
registration=read(f"{group}/manifest.json")
assert registration["jobs"]==read("discovery-courier-200-v77-audited/manifest.json")["jobs"]
sig78=registration["environment"]["interface"]["state_sha256"]
summary=read(f"{group}/RESULT.json")
rows=[]
for name,checksum in summary["shards"].items():
    path=root/group/name
    assert sha256(path.read_bytes()).hexdigest()==checksum
    rows.extend(map(json.loads,gzip.open(path,"rt")))
assert len(rows)==200 and sum(len(r["actions"]) for r in rows)==32670
for r,job in zip(rows,registration["jobs"]):
    assert (r["seed"],r["strategy"])==(job["seed"],job["strategy"]) and is_clean({"after":dict(reason=r["reason"],flagged=bool(r["first_issue"] or r["incomplete_action_sets"] or r["semantic_counts"] or r["action_gap_counts"]))})
    assert r["process_rng"]["process_initial_words"]==job["process_rng"]["initial_words"] and r["determinism"]["matched"]
retained=read("development_pairs/v78/RETAINED.json")["cases"]
assert len(retained)==18 and sum(map(is_clean,retained))==16
assert {r["label"] for r in retained if not is_clean(r)}=={"315","3260"} and all(r["version"]==sig78 and r["after"]["repeat"] for r in retained)
inputs=fields=0
for i in range(1,6):
    folder=root/f"development_pairs/v78/originals/random0{i}"
    ep,review,cmp=(json.loads((folder/n).read_bytes()) for n in ("EPISODE.json","REVIEW.json","COMPARISON.json"))
    assert ep["reason"]=="loss" and ep["determinism"]["matched"] and cmp["signature"]["state_sha256"]==sig78
    assert review["passing_in_measured_scope"] and review["first_problem"] is None
    assert review["checked_original_inputs"]==ep["original_inputs"] and ep["review_sha"]==sha256((folder/"REVIEW.json").read_bytes()).hexdigest()
    assert ep["compare_sha"]==sha256((folder/"COMPARISON.json").read_bytes()).hexdigest()
    inputs+=ep["original_inputs"];fields+=ep["state_groups"]
assert (inputs,fields)==(1216,22493)
pairs=read("development_pairs/elite_modifiers/BOTH_ORDERS.json")
assert (pairs["signature"],pairs["original_states"],pairs["original_inputs"])==(sig78,35,25)
for index,orders in pairs["cases"].items():
    for when,key in (("before","BEFORE_"),("after","")):
        p=root/f"development_pairs/elite_modifiers/RETAIL_{key}{index}.json"
        raw=json.loads(p.read_bytes())
        assert raw["source"]==pairs["original"] and sha256(p.read_bytes()).hexdigest()==orders[when]["source"]
        assert [r["options"] for r in raw["rows"]]==[r["options"] for r in orders[when]["observed"]]
assert read("oracles/V78.json")["candidate_issues"]==0
print("Verified the v77 fixed cohort, all 1,028 rechecks, v78 original episodes, paired reward orders, and both outstanding floor-eight cases.")
group="background_native/development/random06"
source=read(f"{group}/REPORT.json")
sealed=read(f"{group}/PUBLICATION.json")
assert sha256((root/group/sealed["archive"]).read_bytes()).hexdigest()==sealed["sha256"]
assert source["generated_by_original"] and source["original_seed_set"] is False and not source["official_holdout"]
assert (source["floor"],source["hp"],source["gold"],source["native_steps"],source["paired"])==(7,0,39,123,123)
group="development_pairs/v78/originals/random06"
six=read(f"{group}/CHECKS.json")
comparison=read(f"{group}/COMPARISON.json")
ep=read(f"{group}/EPISODE.json")
assert comparison["signature"]["state_sha256"]==sig78 and comparison["seed"]==source["seed"]==7676086948238941996
assert comparison["naturally_replayed"] and comparison["passing_in_measured_scope"] and comparison["first_problem"] is None
assert len(comparison["previous_findings"])==six["deliberately_wrong_amounts_rejected"]==10
assert six["reports"]["raw"]==source["comparison_sha256"] and six["reports"]["reviewed"]==ep["compare_sha"]==sha256((root/group/"COMPARISON.json").read_bytes()).hexdigest()
assert ep["reason"]=="loss" and ep["determinism"]["matched"] and (ep["original_inputs"],ep["state_groups"])==(123,2307)
assert sum("retail_class" in item for item in six["original_objects"])==8 and sum(item.get("original_move")==5 for item in six["original_objects"])==2
assert all(s["encoded"]==s["expected"] for s in comparison["sleep_flag_comparisons"])
fixed78=read("physical-v78-regression/RESULT.json")
ends78=read("physical-v78-regression/CONTINUED_CAPS.json")
assert fixed78["archive_sha256"]==ends78["original_archive_sha256"]==sha256((root/"physical-v78-regression/games.jsonl.gz").read_bytes()).hexdigest()
assert fixed78["summary"]["outcomes"]=={"loss":693,"cap":11} and fixed78["summary"]["deaths_with_partial_action_sets"]==11
assert ends78["naturally_completed"]==11 and all(c["outcome"]=="loss" and c["repeat"]["matched"] and not c["incomplete_action_sets"] for c in ends78["cases"])
print("Verified the sixth blank-seed retail original, all ten resolved reports, and the v78 fixed cohort.")

group="development_pairs/v78/previously_flagged"
rerun=read(f"{group}/RESULT.json")
rows=list(map(json.loads,gzip.open(root/group/"cases.jsonl.gz","rt")))
assert len(rows)==rerun["previous_findings"]==540 and all(r["after"]["repeat"] for r in rows)
assert sum(map(is_clean,rows))==rerun["clean"]==37 and len(rerun["remaining"])==503
assert [r["job"] for r in rows]==read(f"{group}/manifest.json")["jobs"]
assert sorted(r["job"]["index"] for r in rows if not is_clean(r))==rerun["remaining"]
print("Verified all 540 independently repeated prior findings on v78.")

six=read("acceptance_wide/SIX_DEVELOPMENT_ORIGINALS.json")
assert len(six["originals"])==6 and six["fields_and_process_preserved_for_all"]
assert (six["total_inputs"],six["total_groups"],six["formal_seeds_created"],six["optimizer_updates"])==(1339,24800,0,0)
probe=read("acceptance_wide/V78_TRAINER_PROBE.json")
assert probe["interface"]["state_sha256"]==sig78 and probe["selected"] in probe["legal"]
assert probe["round_trip"] and probe["optimizer_updates"]==0 and probe["parameters_before"]==probe["parameters_after"]
print("Verified six recordings through the admission runner and the signed neural-policy forward pass.")
