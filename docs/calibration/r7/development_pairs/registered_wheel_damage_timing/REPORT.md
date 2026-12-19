# Random original 23 · Wheel of Change injury

Seed 3827361769267720133, Silent A20. All five installed-game trials replay the first 45 real commands before reaching the same floor-two wheel with 40/66 HP, 119 gold and Liquid Memories. The original game hashes to `880ca5646d02065a061bbbdf7cc106dc1443d5afc6b9560f512486b098fd627b`. No wheel state or reward was injected.

| Original button | HP before | HP after | Result |
| --- | ---: | ---: | --- |
| Play | 40 | 40 | Opens Spin. The wheel RNG counter stays at 0. |
| Spin | 40 | 40 | Advances the counter to 1, selects prize 5 and displays “Lose 9 HP.” |
| Prize? | 40 | 31 | Applies the nine-point injury and opens Leave. |
| Leave | 31 | 31 | Returns to the map. |

Four independent original runs discard Liquid Memories on Play, Spin, Prize? and Leave respectively. Discard preserves HP, gold, the current button and all other supplies. Each branch then continues to the map. A fifth run keeps the potion and records the game's two random-state words and its counter. Both words and the counter match the simulator on all five boundaries.

Five paired replays pass 293 state, action and transition comparisons. The independent button checker verifies all eight original-to-model and model-to-original bindings across the four event pages. It rejects 17 counterexamples, including a changed injury quote, another event, a disabled button, a different potion and a changed HP value.

The standalone candidate replays 117 original inputs and all 234 before/after HP, max HP, money, floor and act comparisons. Input 118 is the separate Liquid Memories card-selection case. `ROUTE_23.json` records exactly where that standalone check ends. The correction applies to the evidenced nonlethal Act 1 injury when the Silent holds Ring of the Snake and has two potion slots, with Liquid Memories or an empty first slot and an empty second slot.

The runtime entry point is `candidate.wrap(parent)`. The original-to-model control checker is `controls.wrap(parent)`. The independent runtime signature is `84dec48000347151ccf84ed0d98443af55b213fc28788206cb731888661e301d`. The reference inventory is in `RESULT.json`, with the hash of each individual original and model replay.
