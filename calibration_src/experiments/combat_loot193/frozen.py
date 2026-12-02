"""Explicit engine from the archived 448-run evaluator."""
from experiments.permanent_grid193.cancel import PermanentPreviewCancelMixin
from experiments.permanent_grid193.session import PermanentGridMixin
from experiments.reward_resolution193.session import PaidCardsMixin
from experiments.opening_outcomes193.session import PaidGoldOpeningMixin
from experiments.stolen_gold193.session import GoldEngine

class Frozen(PermanentPreviewCancelMixin,PermanentGridMixin,PaidCardsMixin,PaidGoldOpeningMixin,GoldEngine):
    pass
