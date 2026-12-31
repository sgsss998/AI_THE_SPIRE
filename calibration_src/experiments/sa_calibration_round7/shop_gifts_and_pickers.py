"""Physical shop gifts and delayed potion selections with settled casualties."""
from dataclasses import replace
from . import library_and_designer as parent
from .late_shops.gifts import session as cauldron, orrery
from .late_shops.mirror import session as mirror
from .late_shops.acquisitions import session as acquisitions
from .deep_state.darkling_blast import session as blast
from .casualty_pickers import session as potions
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG = "+r7-shop-gifts-and-pickers-v58"

def make_engine(*, neow_curse_timing="settled"):
    engine = parent.make_engine(neow_curse_timing=neow_curse_timing)
    cauldron.install(engine)
    orrery.install(engine)
    mirror.install(engine)
    acquisitions.install(engine)
    return blast.install(engine)

class Session(Projected):
    def project(self, frame):
        f = blast.project(mirror.project(frame,self.engine),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(potions.attach(parent.make_session(engine)),engine)

def interface_signature():
    files = ("shop_gifts_and_pickers.py","late_shops/gifts/session.py","late_shops/gifts/orrery.py",
             "late_shops/gifts/merchant.cpp","late_shops/gifts/CARD_RECEIPTS.json","late_shops/mirror/session.py",
             "late_shops/acquisitions/session.py","late_shops/acquisitions/ORIGINAL.json",
             "deep_state/darkling_blast/session.py","casualty_pickers/session.py")
    return version(parent.interface_signature(),make_session,TAG,files)
