"""The 3446-field Panache extension of the signed 3445-field Jaw Worm and Cauldron edition."""
from experiments.sa_calibration_round7 import returned_shop_and_jaw_thorns as panache_parent
from .compose import wrap
edition=wrap(panache_parent,panache_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
