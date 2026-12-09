"""Explicit fixtures for factors that can affect entry to a boss treasure room."""
CASES=(
 ('neither',0,-1,(),35),('blue_only_no_bank',4,-1,(),35),('all_keys_no_bank',7,-1,(),35),
 ('active',0,1,(),35),('blue_active',4,1,(),35),('all_keys_active',7,1,(),35),('ruby_only_natural',1,1,(),35),
 ('spent',7,0,(),35),('active_bloody',7,1,('BLOODY_IDOL',),35),('capped_bloody',4,1,('BLOODY_IDOL',),69),
 ('full_bloody',7,1,('BLOODY_IDOL',),71),('spent_bloody',4,0,('BLOODY_IDOL',),35),
 ('no_bank_bloody',0,-1,('BLOODY_IDOL',),35),('ecto',7,1,('ECTOPLASM',),35),
 ('ecto_bloody',7,1,('ECTOPLASM','BLOODY_IDOL'),35),('no_heal',4,1,('BLOODY_IDOL','MARK_OF_THE_BLOOM'),35),
 ('meal',7,1,('MEAL_TICKET',),35),('flower',4,1,('BLOODY_IDOL','MAGIC_FLOWER'),35),
 ('ordinary_gold_modifier',0,1,('GOLDEN_IDOL',),35),('fish',4,1,('CERAMIC_FISH',),35),
)
