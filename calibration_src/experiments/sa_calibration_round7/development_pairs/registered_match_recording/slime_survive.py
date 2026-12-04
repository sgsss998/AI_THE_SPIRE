from .recover import HERE
from ..registered_guardian_terminal.model import build
from tempfile import TemporaryDirectory
from functools import lru_cache
@lru_cache
def control():
    with TemporaryDirectory() as root:return build(root,HERE/'SlimeControl.cpp','_r7_seven_slime_survival')
def heal(env):return control().heal(env)
