"""Step 4 owner decision (2026-12-13): SiOx-variant properties do not transfer.

`neg_activation_energy`, `neg_bruggeman_electrode`, `neg_particle_diffusivity`
and `neg_reaction_rate` are measured properties of the LG M50 bi-component
graphite-SiOx negative active material. On a graphite-only target (Prada2013
LFP) they must escalate to REVIEW; on the LG M50 target they are unchanged.
Two lookalikes stay USE on the LFP target because the installed Prada2013 set
adopts exactly those functions (verified by introspection of PyBaMM 26.8.0.0):
`neg_electrode_ocp`, `neg_exchange_current_density`.
"""

from __future__ import annotations

import json
from pathlib import Path

from pybamm_closed_loop.assembly import Rubric, assemble
from pybamm_closed_loop.assembly.lexicon import (
    BUILD_MATERIAL_VARIANT_PARAMETERS,
    has_material_variant_token,
)
from pybamm_closed_loop.cli_app.inputs import read_target

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "data" / "registry" / "registry.json"
NMC = ROOT / "configs" / "v2" / "target_lgm50.yaml"
LFP = ROOT / "configs" / "v3" / "target_lfp_graphite_prada2013.yaml"

VARIANT_SENSITIVE = sorted(BUILD_MATERIAL_VARIANT_PARAMETERS)
BORROWED_BY_PRADA = ["neg_electrode_ocp", "neg_exchange_current_density"]
ASSUMPTIONS_AND_TOPOLOGY = [
    "contact_resistance",
    "neg_entropic_change",
    "negative_electrode_reaction_driven_lam_factor",
    "number_of_cells_connected_in_series_to_make_a_battery",
    "number_of_electrodes_connected_in_parallel_to_make_a_cell",
]


def _assemble(target: Path, version: str):
    return assemble(
        json.loads(REGISTRY.read_text(encoding="utf-8")),
        read_target(target.resolve()),
        Rubric(version),
    )


def _decisions(result) -> dict[str, str]:
    return {d["parameter"]: d["decision"] for d in result.dossiers}


def test_variant_token_detection():
    assert has_material_variant_token("NMC 811 / bi-component graphite-SiOx (10 wt% SiOx)")
    assert has_material_variant_token("silicon-oxide-doped graphite")
    assert not has_material_variant_token("LFP / graphite")
    assert not has_material_variant_token(None)


def test_variant_sensitive_set_is_exactly_the_owner_decision():
    assert VARIANT_SENSITIVE == [
        "neg_activation_energy",
        "neg_bruggeman_electrode",
        "neg_particle_diffusivity",
        "neg_reaction_rate",
    ]


def test_variant_properties_review_on_lfp_unchanged_on_nmc():
    lfp = _decisions(_assemble(LFP, "rubric-v6"))
    nmc = _decisions(_assemble(NMC, "rubric-v6"))
    for parameter in VARIANT_SENSITIVE:
        assert lfp[parameter] == "REVIEW", (parameter, lfp[parameter])
    # The LG M50 target states the SiOx variant (its notes name graphite-SiOx),
    # so its own measured values are unchanged.
    assert nmc["neg_activation_energy"] == "USE"
    assert nmc["neg_bruggeman_electrode"] == "FIX"
    assert nmc["neg_particle_diffusivity"] == "FIX"
    assert nmc["neg_reaction_rate"] == "USE"


def test_prada_borrowed_functions_stay_use_on_lfp():
    lfp = _decisions(_assemble(LFP, "rubric-v6"))
    for parameter in BORROWED_BY_PRADA:
        assert lfp[parameter] == "USE", (parameter, lfp[parameter])


def test_assumptions_and_topology_stay_fix_on_lfp():
    lfp = _decisions(_assemble(LFP, "rubric-v6"))
    for parameter in ASSUMPTIONS_AND_TOPOLOGY:
        assert lfp[parameter] == "FIX", (parameter, lfp[parameter])


def test_rubric_v5_behaviour_unchanged():
    """The v5 decision set is reproducible; only v6 changes."""
    lfp_v5 = _decisions(_assemble(LFP, "rubric-v5"))
    assert lfp_v5["neg_particle_diffusivity"] == "FIX"
    assert lfp_v5["neg_reaction_rate"] == "USE"


def test_decision_counts_recorded_for_both_targets():
    """Counts are recorded so a rubric change is visible, not hidden."""
    nmc = _assemble(NMC, "rubric-v6")
    lfp = _assemble(LFP, "rubric-v6")
    assert nmc.summary()["decisions"] == {"FIX": 19, "REVIEW": 52, "USE": 25}
    assert lfp.summary()["decisions"] == {"FIX": 12, "REJECT": 9, "REVIEW": 70, "USE": 5}
