# Act I boss rewards with Philosopher’s Stone

Both registered floor-16 cutoffs now reach the original unopened floor-17 boss chest. The Slime Boss case (5608) showed 71 gold and three rare cards. The Guardian case (8274) showed 76 gold and three rare cards. In each case the original game generated its rewards after a controlled real boss fight. One branch claimed the gold and a specific card. Another opened the card offer, backed out and proceeded empty-handed. All 164 recorded comparisons matched.

For the Slime Boss, the fixture restored the four medium slimes at the final split and used a controlled Dagger Spray to finish. For the Guardian, the fixture restored the final 12 HP and 21 poison, then ended the turn. These are four original end-of-battle experiments. The earlier floors were replayed in the simulator using the recorded seed, policy and random initial state.

The same candidate replayed each whole simulator route twice. Case 5608 died normally on floor 24, at step 434. Case 8274 advanced from step 209 to step 345, then stopped on floor 22 at an unverified death boundary. Both passed the original boss-reward cutoff. The candidate only admits the two verified relic sets and enemy rosters.

Run `python3 verify.py --evidence <folder>` against the archived JSON and compressed routes. Candidate identity and the separate results are in RESULTS.json.
