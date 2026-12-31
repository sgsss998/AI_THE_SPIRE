"""S3118/A189 Leave page for the observed Ring of the Snake → Black Star exchange."""
from experiments.policy_neow_cards.session import page, require
from experiments.reward_relic_scope.combined import CompactPolicySession as V6Session
from silent_env.observation import schema

VERSION = "silent-compact-neow-black-star-v7"
RELICS = schema()["enums"]["RelicId"]
RING = RELICS["RING_OF_THE_SNAKE"] + 1
BLACK_STAR = RELICS["BLACK_STAR"] + 1


class CompactPolicySession(V6Session):
    def __init__(self):
        super().__init__()
        self._version_name = VERSION

    def _direct_result(self, prior, source, aid):
        old, new = prior.state.vector, source.state.vector
        if aid != 113 or old[340:346] != (9,19,7,0,0,1) or new[32] != BLACK_STAR:
            return super()._direct_result(prior,source,aid)

        require(prior.page == "NEOW_OFFERS" and source.page == "DELEGATED" and not source.done
                and old[:10] == (59,66,99,0,1,20,1,0,10,6) and new[6:10] == (5,0,10,0)
                and old[22:24] == (13,1) and old[32:112] == (RING,0) + (0,)*78
                and new[:6] == old[:6] and new[10:32] == old[10:32]
                and new[33:322] == old[33:322] and new[706:1769] == old[706:1769]
                and new[1770:2683] == old[1770:2683] and new[2748:2968] == old[2748:2968]
                and new[3114:] == old[3114:] and source.engine_steps == prior.engine_steps+1,
                "Neow exchange needs exactly one new Black Star and no other observed changes")
        visible = list(old)
        visible[32] = BLACK_STAR
        visible[322:706] = [8,0,0,0,0,1] + [0]*378
        visible[1769] = 1
        visible[2683:2748] = [2]+[0]*64
        visible[2968:3114] = [2,1]+[0]*144
        return self._version(page(source,"NEOW_RESULT",visible,{110}))
