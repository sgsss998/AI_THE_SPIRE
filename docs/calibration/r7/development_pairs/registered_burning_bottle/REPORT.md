# Burning Sentries, Bottled Tornado and emerald key

For case 6170 we restored the registered A20 elite room, relic pools and reward random streams. The original game awarded 34 gold, Bottled Tornado, an emerald key, Flex Potion and a card choice after a controlled final hit on the three Sentries. Two original trials reversed the order of the relic and the key. Both could be claimed; the picker offered Noxious Fumes, the permanent deck's 14th card. Its UUID matched the original deck and the simulator encoded the same permanent position.

All 167 comparisons passed across the two pickup orders. The registered simulator policy then continued from its old stop at step 216 to a different reward issue after the floor-17 boss chest, step 338. Two runs produced the same complete action trace. The controlled original trials covered the victory and rewards; the full routed continuations used the simulator.

Run `python3 verify.py --evidence <folder>` against the original, paired and compressed simulator records.
