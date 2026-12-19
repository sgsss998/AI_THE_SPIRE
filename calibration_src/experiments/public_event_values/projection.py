"""Public event offers for four vanilla events, in the existing 146-slot supplement."""
from dataclasses import dataclass
import re

FIELDS = ("hp_loss", "gold_cost", "gold_gain", "heal", "max_hp_delta",
          "damage_chance_percent", "relic_chance_percent", "card_count")
IDS = {"The Cleric": 43, "World of Goop": 56, "Shining Light": 42, "Big Fish": 10}
# Each number has a meaning only in this event, on this page and slot.
PAGES = {
    "World of Goop": (
        (r"\[收集金币\] 获得 (\d+) 金币。 失去 (\d+) 生命。", r"\[Gather Gold\] Gain (\d+) Gold\. Lose (\d+) HP\.", ("gold_gain", "hp_loss")),
        (r"\[放手吧\] 失去 (\d+) 金币。", r"\[Leave It\] Lose (\d+) Gold\.", ("gold_cost",))),
    "The Cleric": (
        (r"\[治疗\] (\d+) 金币 ： 回复 (\d+)。", r"\[Heal\] (\d+) Gold: Heal (\d+) HP\.", ("gold_cost", "heal")),
        (r"\[净化\] (\d+) 金币 : 从你的牌组中 移除一张牌。", r"\[Purify\] (\d+) Gold: Remove a card from your deck\.", ("gold_cost",)),
        (r"\[离开\]", r"\[Leave\]", ())),
    "Shining Light": (
        (r"\[走进\] 随机升级 (\d+) 张牌。 失去 (\d+) 生命。", r"\[Enter\] Upgrade (\d+) random cards\. Lose (\d+) HP\.", ("card_count", "hp_loss")),
        (r"\[离开\]", r"\[Leave\]", ())),
    "Big Fish": (
        (r"\[香蕉\] 回复 (\d+) 生命。", r"\[Banana\] Heal (\d+) HP\.", ("heal",)),
        (r"\[甜甜圈\] 最大生命值 \+(\d+) 。", r"\[Donut\] Max HP \+(\d+)\.", ("max_hp_delta",)),
        (r"\[盒子\] 获得一件遗物。 被诅咒——悔恨。", r"\[Box\] Obtain a Relic\. Become Cursed - Regret\.", ()))}
LOCKED = {
    ("The Cleric", 0): (r"\[锁定\] 需要： \d+ 金币。", r"\[Locked\] Requires: \d+ Gold\."),
    ("The Cleric", 1): (r"\[锁定\] 需要： \d+ 金币。", r"\[Locked\] Requires: \d+ Gold\."),
    ("Shining Light", 0): (r"\[锁定\] 需要： 可以升级的牌", r"\[Locked\] Requires: Upgradeable Cards")}
class Unsupported(ValueError):
    """An incomplete or unrecognised public page cannot supply the event block."""

@dataclass
class EventProjection:
    event_id: str
    phase: int
    options: list
    # Native dense choice index -> physical option slot for the A adapter.
    choice_slots: list

    def value(self):
        rows = self.options + [{} for _ in range(16 - len(self.options))]
        return {"phase": self.phase, "options": [{k: row.get(k) for k in FIELDS} for row in rows]}

def from_native(game):
    if game.get("screen_type") != "EVENT":
        raise Unsupported("not an event page")
    screen = game.get("screen_state") or {}
    event = screen.get("event_id")
    if event not in PAGES:
        raise Unsupported("unreviewed event")
    options = screen.get("options")
    if not isinstance(options, list) or not all(isinstance(o,dict) for o in options):
        raise Unsupported("missing options")
    phase = 0
    rules = PAGES[event]
    if len(options) == 1:
        rules = ((r"\[离开\]",r"\[Leave\]",()),)
        phase = 1
    if len(options) != len(rules):
        raise Unsupported("unreviewed page layout")
    rows, slots, labels = [], [], []
    for slot, (option, (zh, en, fields)) in enumerate(zip(options, rules)):
        if not isinstance(option.get("text"), str) or type(option.get("disabled")) is not bool:
            raise Unsupported("missing text or disabled state")
        text = " ".join(option["text"].split())
        if option["disabled"]:
            if "choice_index" in option or not any(re.fullmatch(rule,text) for rule in LOCKED.get((event,slot),())):
                raise Unsupported("unreviewed locked option")
            rows.append({})   # A locked requirement is not an offered payment.
            continue
        index = option.get("choice_index")
        if type(index) is not int or index != len(slots):
            raise Unsupported("ambiguous command index")
        match = re.fullmatch(zh,text) or re.fullmatch(en,text)
        label = option.get("label")
        if not match or not isinstance(label,str) or not text.startswith("["+label+"]"):
            raise Unsupported("unreviewed option text")
        slots.append(slot)
        labels.append(label)
        row = dict(zip(fields, map(int, match.groups()), strict=True))
        if phase == 0 and event == "The Cleric" and slot == 1:
            row["card_count"] = 1  # Exact reviewed option means remove one card.
        rows.append(row)
    if game.get("choice_list") != labels:
        raise Unsupported("public choices disagree with option slots")
    return EventProjection(event,phase,rows,slots)
