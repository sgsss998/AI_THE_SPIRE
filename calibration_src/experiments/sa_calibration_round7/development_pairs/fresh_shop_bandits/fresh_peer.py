"""Use the scoped seven-slime target mapping and the full original event/cancel driver together."""
from pathlib import Path
import sys
import original_peer
from native_menu import select

prior=original_peer.select_action
def choose(snapshot,previous,tools):
    return select(snapshot,previous,tools,prior)
original_peer.select_action=choose
original_peer.main(Path(sys.argv[1]))
