"""Choose a progressing public input when an exploratory policy would keep undoing its choice."""

def selection_action(frame, legal):
    """Return a legal progressing action or None when this policy has no special handling."""
    values=frame.state.vector
    if frame.page.endswith("PREVIEW") and 172 in legal:
        return 172
    # A mandatory staged discard has to accumulate cards one at a time.
    # Their original slots can turn into 'unselect' bindings as the hand changes.
    if values[6:8]==(9,1) and values[26]==21 and values[28]>0:
        if 172 in legal:
            return 172
        return next((a for a in legal if 110<=a<120),None)
    return None
