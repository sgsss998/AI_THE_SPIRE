"""Revisit the eight actual choices, real-game recordings and both naturally repeated runs."""
from . import checkpoint,negative,natural,retail_check,sources,warnings
def run():
    sources.run()
    checkpoint.run()
    negative.run()
    retail_check.run()
    natural.run()
    warnings.run()
if __name__=='__main__':run()
