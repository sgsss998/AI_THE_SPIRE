"""One versioned interface signature for environments, samples and models."""
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
from .actions import A189_SIZE, A189_VERSION, ADAPTER_VERSION, SIM_SIZE
from .observation import (BASE_DIMENSION, BASE_OBS_VERSION, OBSERVATION_DIMENSION,
                          SCHEMA_SHA256, SCHEMA_VERSION, UPSTREAM_COMMIT)
from .policy_actions import POLICY_VERSION, NATIVE_VERSION


class InterfaceMismatch(ValueError):
    pass


@dataclass(frozen=True)
class InterfaceSignature:
    state_version: str
    state_sha256: str
    card_registry_sha256: str
    action_version: str
    action_adapter_version: str
    action_contract_sha256: str
    action_coordinates: str
    action_source_sha256: str
    state_decoder_sha256: str
    backend_build_sha256: str
    backend_commit: str
    backend_observation_version: int
    backend_observation_dimension: int
    backend_actions: int
    observation_dimension: int
    actions: int

    @classmethod
    def current(cls):
        """The existing native-coordinate audit boundary, never a model tag."""
        return cls._current(policy=False)

    @classmethod
    def for_policy(cls):
        """Candidate model contract; its existence does not admit training."""
        return cls._current(policy=True)

    @classmethod
    def for_policy_193(cls):
        """New append-only policy action language and current model-facing state representation."""
        from . import action193
        root = Path(__file__).resolve().parents[2]
        contract_path = root / "contracts/policy_actions_193.json"
        contract = json.loads(contract_path.read_bytes())
        old = cls.for_policy()
        previous = contract["inherits"]
        native_file = root/"contracts/actions.json"
        controls = json.loads(native_file.read_bytes())["a189"]["controls"]
        if (contract["version"] != action193.POLICY_VERSION or contract["native_version"] != action193.NATIVE_VERSION
                or contract["size"] != action193.ACTION_COUNT or contract["coordinates"] != old.action_coordinates
                or previous["policy"] != old.action_version or previous["source_sha256"] != old.action_contract_sha256
                or previous["native_source_sha256"] != sha256(native_file.read_bytes()).hexdigest()
                or contract["existing_controls"] != {"end_turn":controls["end"], "confirm":controls["confirm"]}
                or previous["preserved_action_ids"] != [0,188]
                or contract["state"]["observation_dimension"] != old.observation_dimension
                or contract["simulator"]["action_count"] != old.backend_actions):
            raise InterfaceMismatch("The appended action contract and pinned parent disagree")
        choices = contract["displayed_choices"]
        ids = [action193.choice_action(i) for i in range(choices["count"])]
        declared = []
        for group in choices["segments"]:
            first, last = group["action_ids"]
            slots = group["slots"]
            if slots != [len(declared), len(declared)+last-first]:
                raise InterfaceMismatch("Choice positions are not contiguous in display order")
            declared.extend(range(first,last+1))
        if ids != declared or len(ids) != action193.CHOICE_COUNT:
            raise InterfaceMismatch("Choice IDs disagree with their contract")

        def digest_sources(names):
            parts = {name:sha256((root/name).read_bytes()).hexdigest() for name in names}
            return sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()

        return replace(old, actions=contract["size"], action_version=contract["version"],
                       action_adapter_version="canonical-row-choice64-v1",
                       action_contract_sha256=sha256(contract_path.read_bytes()).hexdigest(),
                       action_source_sha256=digest_sources(contract["action_sources"]),
                       state_version=contract["state"]["version"],
                       state_sha256=digest_sources(contract["state"]["representation_sources"]),
                       state_decoder_sha256=digest_sources(["src/silent_env/observation.py",
                                                            "experiments/public_hand_fees/session.py"]))

    @classmethod
    def _current(cls, *, policy):
        root = Path(__file__).resolve().parents[2]
        digest = lambda name: sha256((root / "contracts" / name).read_bytes()).hexdigest()
        code_digest = lambda name: sha256((root / "src/silent_env" / name).read_bytes()).hexdigest()
        if policy:
            contract = json.loads((root / "contracts/policy_actions.json").read_text())
            if (contract.get("version") != POLICY_VERSION or contract.get("native_version") != NATIVE_VERSION
                    or contract.get("native_contract_sha256") != digest("actions.json")
                    or contract.get("size") != A189_SIZE
                    or contract.get("coordinates") != "observation_monster_row"):
                raise InterfaceMismatch("Policy coordinate contract differs from its declared source")
        return cls(SCHEMA_VERSION, SCHEMA_SHA256, digest("cards.json"),
                   POLICY_VERSION if policy else A189_VERSION,
                   "canonical-native-target-adapter-v1" if policy else ADAPTER_VERSION,
                   digest("policy_actions.json" if policy else "actions.json"),
                   "observation_monster_row" if policy else "native_original_monster_slot",
                   code_digest("policy_actions.py" if policy else "actions.py"),
                   code_digest("observation.py"), digest("backend_build.json"),
                   UPSTREAM_COMMIT, BASE_OBS_VERSION, BASE_DIMENSION,
                   SIM_SIZE, OBSERVATION_DIMENSION, A189_SIZE)

    def metadata(self):
        return asdict(self)

    def assert_matches(self, actual):
        if not isinstance(actual, dict):
            raise InterfaceMismatch("Interface metadata must be a complete versioned dictionary")
        if set(actual) != set(self.metadata()) or any(type(actual[k]) is not type(v) or actual[k] != v
                                                   for k,v in self.metadata().items()):
            expected = self.metadata()
            differences = {k: {"expected": v, "actual": actual.get(k)}
                           for k, v in expected.items() if k not in actual or type(actual[k]) is not type(v) or actual[k] != v}
            raise InterfaceMismatch("Interface versions/dimensions differ: " + json.dumps(differences))

    def assert_model_dimensions(self, input_width: int, policy_width: int):
        if (type(input_width) is not int or type(policy_width) is not int
                or input_width != self.observation_dimension or policy_width != self.actions):
            raise InterfaceMismatch(f"Model requires {self.observation_dimension} inputs / {self.actions} actions; "
                                    f"got {input_width} / {policy_width}")
