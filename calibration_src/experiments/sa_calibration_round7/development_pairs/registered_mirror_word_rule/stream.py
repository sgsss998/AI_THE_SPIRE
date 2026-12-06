"""Global RNG for one English merchant purchase with the original reduced-effects setting."""
from ..registered_shop_acquisitions import gift_purchase
Sequence=gift_purchase.instant.effects.Sequence
GAP_CALLS=(1,0,2,0,0)

def payment(words,count,pitch):
    random=Sequence((*words,0))
    for _ in range(count+int(pitch)):random.next()
    random.integer(3)
    phrase=random.integer(5)
    random.next();random.next()
    return phrase,random

def unbounded(phrase,words,healed):
    # The original's bounded draws consume one word in this region. Reject a word in the
    # possible rejection tail for any positive 32-bit bound instead of advancing blindly.
    random=Sequence((*words,0))
    for _ in range(GAP_CALLS[phrase]):random.next()
    at_choice=random.state()
    for _ in range(734 if healed else 604):
        if random.next()>>1>(1<<63)-(1<<31):return None
    return at_choice,random.state()
