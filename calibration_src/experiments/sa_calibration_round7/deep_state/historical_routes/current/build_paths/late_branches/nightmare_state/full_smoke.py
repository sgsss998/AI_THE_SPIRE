"""Validate each requested executable on the final campfire/event parent using only small fixtures."""
from . import full,edition,pair,training
from .wide import smoke
def run():
    out=edition.HERE
    pair.compare(full,out/'FULL_PAIR.json')
    training.run(full,full.card_parent,out/'FULL_TRAINER.json')
    smoke.run(full.__name__,out/'FULL_FIXED_SMOKE.json')
if __name__=='__main__':run()
