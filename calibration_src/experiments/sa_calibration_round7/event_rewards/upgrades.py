"""Opening skill upgrades use the original floor-zero music draw, then a Java shuffle."""
from ..event_results.shuffle import murmur,MASK,JAVA_MASK,MULT


def shuffled(seed,eligible):
    first=murmur((int(seed)&MASK) or (1<<63))
    second=murmur(first)
    for _ in range(2):
        first^=(first<<23)&MASK
        first,second=second,first^second^(first>>17)^(second>>26)
    drawn=(first+second)&MASK
    rand=(drawn^MULT)&JAVA_MASK
    cards=list(eligible)
    for size in range(len(cards),1,-1):
        while True:
            rand=(rand*MULT+11)&JAVA_MASK
            bits=rand>>17
            if not size&(size-1):
                chosen=size*bits>>31
                break
            chosen=bits%size
            if bits-chosen+size-1 < 1<<31:
                break
        cards[size-1],cards[chosen]=cards[chosen],cards[size-1]
    return cards
