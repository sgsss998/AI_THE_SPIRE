"""Preserve Horn-verified acid offspring targeting while Weak is active on a living sibling."""
from types import SimpleNamespace
from pathlib import Path
from ..registered_acid_horn_followup import edition as single,session as earlier
from . import live
HERE=Path(__file__).resolve().parent
installer=single.bind(earlier.install,ordinary=live.ordinary)
session=SimpleNamespace(install=installer,install_engine=earlier.install_engine)
names=tuple('development_pairs/registered_acid_horn_weak/'+x for x in ('edition.py','live.py'))+single.files
wrap=single.bind(single.builder.wrap,session=session,TAG='+acid-offspring-living-weak-horn-v2',FILES=names)
runtime,geometry,SilentA20=single.compose(single.previous.parent_geometry,single.previous.rules+(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
