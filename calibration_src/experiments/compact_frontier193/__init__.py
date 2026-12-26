"""Public entry for the combined, versioned Silent A20 experiments."""
from .session import CompactPolicySession


def make_session(backing=None, *, require_settlement=True):
    """Current candidate including the verified opening legality and the configured combat timing."""
    from experiments.neow_talk_mask193 import CompactPolicySession as OpeningLegality
    return OpeningLegality(delegate=CompactPolicySession(backing, require_settlement=require_settlement))


__all__ = ["CompactPolicySession", "make_session"]
