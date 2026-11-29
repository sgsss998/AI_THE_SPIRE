"""Publish S3652/A224 on the signed campfire, event and Nightmare parent."""
from experiments.sa_calibration_round7 import campfire_event_and_nightmare as card_parent
from .edition import wrap
edition=wrap(card_parent,card_parent.interface_signature())
make_engine=edition.make_engine
make_session=edition.make_session
interface_signature=edition.interface_signature
checks=edition.checks
