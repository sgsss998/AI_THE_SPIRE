from functools import lru_cache
from pathlib import Path
from experiments.policy_event_integration.session import load_extension

HERE=Path(__file__).resolve().parent
MANIFEST=HERE/'build/9b0d48b5-db74-45ea-b659-20754fa0f605/BUILD.json'
PIN='224dc8ca0b6edb4a984e97f36f64acf5e8ef73a62a213e55050f99845f582436'


@lru_cache(maxsize=1)
def rules():
    return load_extension(MANIFEST,PIN)
