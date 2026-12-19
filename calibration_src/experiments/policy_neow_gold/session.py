"""Settled Leave page after the no-drawback Neow 100 gold choice."""
from experiments.policy_neow_cards.session import CompactPolicySession as CardSession, page, require

VERSION = "silent-compact-neow-fixed-gold-v5"


class CompactPolicySession(CardSession):
    def __init__(self):
        super().__init__()
        self._version_name = VERSION

    def _direct_result(self, prior, source, aid):
        old = prior.state.vector
        offset = 322 + 6*(aid-110)
        if old[offset:offset+6] != (9,11,2,0,0,1):
            return super()._direct_result(prior,source,aid)

        current = source.state.vector
        require(prior.page == "NEOW_OFFERS" and source.page == "DELEGATED"
                and old[:10] == (59,66,99,0,1,20,1,0,10,6)
                and current[0:2] == old[0:2] and current[2] == old[2]+100
                and current[3:6] == old[3:6] and current[6:10] == (5,0,10,0)
                and current[10:322] == old[10:322] and current[706:1761] == old[706:1761]
                and current[1761:1769] == old[1761:1769] and current[1770:2683] == old[1770:2683]
                and current[2748:2968] == old[2748:2968] and current[3114:] == old[3114:]
                and source.engine_steps == prior.engine_steps+1 and not source.done,
                "Neow gold receipt has unexpected side effects")
        data = list(old)
        data[2] = current[2]
        data[322:706] = [8,0,0,0,0,1] + [0]*378
        data[1769] = 1
        data[2683:2748] = [2]+[0]*64
        data[2968:3114] = [2,1]+[0]*144
        return self._version(page(source, "NEOW_RESULT", data, {110}))
