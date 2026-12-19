"""Independent original-game captures plus original rule checks for remaining categories."""
from hashlib import sha256
import json
from pathlib import Path
from silent_env.native_compare import verify_capture_record
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL, JAR
from experiments.sa_calibration_round5.reference import sha

ROOT = Path(__file__).resolve().parents[4]


def captures(case, seqs):
    root = ROOT / "native_runtime" / case
    source = next((root / "bridge/sessions").glob("*/raw.jsonl"))
    journal = next((root / "native_oracle").glob("*/native_oracle.jsonl"))
    bridges = {}
    with source.open() as f:
        for l in f:
            row = json.loads(l)
            if row["sequence"] in seqs:
                bridges[row["raw"]["capture_alignment"]["native_record_sequence"]] = row
    ret = {}
    with journal.open() as f:
        for line in f:
            n = json.loads(line)
            if n["seq"] not in bridges:
                continue
            b = bridges[n["seq"]]
            meta = b["raw"]["capture_alignment"]
            i = b["sequence"]
            cap = verify_capture_record(
                n,
                bridge_row=b,
                scope=dict(
                    native_session=meta["native_session"],
                    native_after_sequence=0,
                    native_through_sequence=n["seq"],
                    bridge_session=b["session"],
                    bridge_sequence=i,
                ),
            )
            assert cap.evidence["exact_capture_binding"]
            ret[i] = (b, cap)
            if len(ret) == len(seqs):
                break
    assert set(ret) == set(seqs)
    return ret, dict(bridge=sha(source), native=sha(journal))


def mixed():
    source, ids = captures("compact_native_004", (85, 86, 87))
    result = []
    for i, (b, c) in sorted(source.items()):
        g = b["raw"]["game_state"]
        m = c.payload["monsters"]
        p = {x["id"]: x["amount"] for x in c.payload["player"]["powers"]}
        assert [x["id"] for x in m] == ["FungiBeast", "SpikeSlime_M"]
        assert [x["hp"] for x in m] == [
            a["current_hp"] for a in g["combat_state"]["monsters"]
        ]
        result.append(
            dict(
                seq=i,
                seed=g["seed"],
                hp=[x["hp"] for x in m],
                vulnerable=p.get("Vulnerable", 0),
                corpse_powers=m[0]["powers"],
                dying=m[0]["is_dying"],
                dead=m[0]["is_dead"],
                native=c.evidence["post_native_sha256"],
            )
        )
    assert [r["hp"] for r in result] == [[1, 30], [0, 30], [0, 24]] and [
        r["vulnerable"] for r in result
    ] == [0, 2, 2]
    assert [r["dying"] for r in result] == [False, True, True] and not any(
        r["dead"] for r in result
    )
    assert all(
        any(x["id"] == "Spore Cloud" and x["amount"] == 2 for x in r["corpse_powers"])
        for r in result
    )
    return dict(frames=result, files=ids)


def offers():
    out = []
    for case, i in [
        ("compact_fixture_skill_001", 4),
        ("compact_native_sa_round4_unseeded_001", 324),
    ]:
        retained, hashes = captures(case, (i - 1, i, i + 1))
        b, cap = retained[i]
        g = b["raw"]["game_state"]
        options = cap.payload["independent_legal_actions"]
        expected = options["semantic_actions"]
        assert (
            g["screen_type"] == "CARD_REWARD"
            and g["combat_state"]
            and g["screen_state"]["skip_available"]
        )
        assert options["status"] == "complete" and not options["unknown_domains"]
        assert [(r["type"], r.get("choice_index")) for r in expected] == [
            ("choose", 0),
            ("choose", 1),
            ("choose", 2),
            ("cancel", None),
        ]
        cards = g["screen_state"]["cards"]
        assert [r["id"] for r in cards] == [x["object_id"] for x in expected[:3]]
        assert [r["uuid"] for r in cards] == [x["object_uuid"] for x in expected[:3]]
        out.append(
            dict(
                seed=g["seed"],
                seq=i,
                original_actions=[110, 111, 112, 177],
                cards=[r["id"] for r in cards],
                native=cap.evidence["post_native_sha256"],
                files=hashes,
            )
        )
    return out


def rules():
    names = (
        "powers.CurlUpPower#onAttacked",
        "monsters.AbstractMonster#damage",
        "core.AbstractCreature#loseBlock",
        "powers.RegenerateMonsterPower#atEndOfTurn",
        "powers.SporeCloudPower#onDeath",
        "actions.unique.DiscoveryAction",
        "screens.CardRewardScreen#customCombatOpen",
        "potions.ColorlessPotion#use",
        "potions.SkillPotion#use",
        "potions.PowerPotion#use",
        "potions.AttackPotion#use",
    )
    rules = dump(names)
    proof = {}

    def code(name, method, need):
        text = "\n".join(rules[name][method])
        assert all(n in text for n in need), (name, need)
        proof[name + "." + method] = sha256(text.encode()).hexdigest()

    code(
        "powers.CurlUpPower",
        "onAttacked(Lcom/megacrit/cardcrawl/cards/DamageInfo;I)I",
        ["currentHealth:I\n15: IF_ICMPGE ->112"],
    )
    code(
        "monsters.AbstractMonster",
        "damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V",
        [
            "677: INVOKEVIRTUAL com.megacrit.cardcrawl.monsters.AbstractMonster.die()V",
            "686: IFEQ ->764",
            "765: GETFIELD com.megacrit.cardcrawl.monsters.AbstractMonster.currentBlock:I\n768: IFLE ->831",
            "772: INVOKEVIRTUAL com.megacrit.cardcrawl.monsters.AbstractMonster.loseBlock()V",
        ],
    )
    code("core.AbstractCreature", "loseBlock()V", ["currentBlock:I"])
    code("powers.RegenerateMonsterPower", "atEndOfTurn(Z)V", ["HealAction.<init>"])
    code("powers.SporeCloudPower", "onDeath()V", ["VulnerablePower.<init>", "addToTop"])
    code(
        "actions.unique.DiscoveryAction",
        "update()V",
        [
            "cardType:Lcom/megacrit/cardcrawl/cards/AbstractCard$CardType;\n48: IFNULL ->55",
            "51: ICONST_1\n52: GOTO ->56\n55: ICONST_0",
            "CardRewardScreen.customCombatOpen",
        ],
    )
    owner = "actions.unique.DiscoveryAction"
    field = "PUTFIELD com.megacrit.cardcrawl.actions.unique.DiscoveryAction.cardType:"
    colorless = rules[owner]["<init>(ZI)V"]
    assert len([line for line in colorless if field in line]) == 1
    code(owner, "<init>(ZI)V", ["15: ACONST_NULL\n16: " + field])
    code(
        owner,
        "<init>(Lcom/megacrit/cardcrawl/cards/AbstractCard$CardType;I)V",
        ["39: ALOAD_1\n40: " + field],
    )
    code(
        "screens.CardRewardScreen",
        "customCombatOpen(Ljava/util/ArrayList;Ljava/lang/String;Z)V",
        ["skippable:Z", "SkipCardButton.show()V", "SkipCardButton.hide()V"],
    )
    for key in ("Colorless", "Skill", "Power", "Attack"):
        name = "potions." + key + "Potion"
        method = next(iter(rules[name]))
        code(
            name,
            method,
            ["DiscoveryAction.<init>(ZI)V"]
            if key == "Colorless"
            else ["AbstractCard$CardType." + key.upper(), "DiscoveryAction.<init>"],
        )
    assert sha(JAR) == RETAIL
    return dict(original=RETAIL, methods=proof)
