# Golden Wing · random original 25

The original Silent A20 game reached floor 12 with 36/76 HP, 76 gold, Fairy in a Bottle and Entropic Brew. At input 232 the player declined the statue. Its confirmation page still offered four real inputs. The previous public interface moved straight to the map.

| Input on the confirmation page | Original result |
| --- | --- |
| Drink Entropic Brew from slot 1 | Slot 1 received Attack Potion. Fairy stayed in slot 0. The character remained at the statue. |
| Discard Fairy from slot 0 | Slot 0 became empty. Entropic Brew and the Leave option remained available. |
| Discard Entropic Brew from slot 1 | Slot 1 became empty. Fairy and the Leave option remained available. |
| Choose Leave | The original map opened at the same floor-12 node with both items still in their original slots. |

The brew branch was played from Neow using the natural route's original 232 commands. The other three branches used the game's main-menu Continue on that replay's own floor-12 automatic save. Each checked the original opening against recorded step 232 before making its alternate choice. The archive records the save and game hashes. Running original.py with the desired branch also replays the original prefix independently from Neow.

All four model branches passed 102 comparisons of screen, character, deck, relics, ordered potion slots and their actual controls. An independent two-way checker also validates the physical slot, current page and original button. With input 233 now mapped to Leave, the standalone model replays 329/329 commands and all 658 before/after HP, max HP, gold, floor and act comparisons. Both ended on floor 16 with 0/76 HP and 108 gold. Other combat fields retain their separate checks.

The runtime entry point is `candidate.wrap(parent)`. The real-game control comparison is `controls.wrap(parent)`. The scope starts from the Act 1 decline with the middle option locked, the documented three relics and the two recorded potions. The independent runtime is `0d31ea0920dd951aaa4deb03a3c0f46f0d5d2cbe31c430caef16fd929c5d79e8`. Raw original samples, paired model observations and file digests are in `RESULT.json`.
