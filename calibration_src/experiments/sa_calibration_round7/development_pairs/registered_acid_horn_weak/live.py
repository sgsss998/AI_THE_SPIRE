"""Only a targetable offspring can carry the newly accepted Weak counter."""
from ..registered_acid_horn_followup import session as earlier
def ordinary(w):
    rows=[]
    for m in w['rows']:
        if not m['powers']:
            rows.append(m)
            continue
        if set(m['powers'])!={'WEAK'} or not m['targetable'] or not m['hp'] or not 1<=m['powers']['WEAK']<=2:
            return False
        rows.append(dict(m,powers={}))
    return earlier.ordinary(dict(w,rows=rows))
