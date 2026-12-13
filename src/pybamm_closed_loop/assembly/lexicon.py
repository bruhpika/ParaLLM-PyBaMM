"""Auditable keyword lexicon for parsing free-text experimental conditions.

The parameter registry stores conditions as free text (e.g.
``"LG M50 21700, extracted electrodes"``), so the applicability rubric needs a
deterministic way to recover comparable facts (cell product, format, chemistry
family) from those strings.

Design rules (auditable, no guessing):
- Every keyword is listed here, so a reviewer can see exactly why a candidate
  scored the way it did.
- Nothing is inferred silently: an unrecognised string yields
  ``None`` (unknown), never a default value. Unknown facts lower confidence
  but never block a candidate by themselves.
- Chemistry matching is done on **family** labels (``NMC``, ``LFP``, ``LCO``,
  ``NCA``, ``LMO``, ``Li-metal``, ``graphite``...) so that, e.g., NMC111 and
  NMC811 are "same family, different composition" rather than "unknown".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# cell product identifiers seen in the corpus (substring match, case-insensitive)
CELL_PRODUCTS: tuple[str, ...] = (
    "lg m50",
    "lgnm50",
    "prada",
    "oregan",
    "ecker",
    "marquis",
    "m50",
)

# cylindrical/pouch/coin format keywords -> canonical format labels
FORMAT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "21700": ("21700",),
    "18650": ("18650",),
    "pouch": ("pouch",),
    "coin": ("coin cell", "coin-cell", "coin"),
    "cylindrical": ("cylindrical", "cylinder", "can"),
    "prismatic": ("prismatic",),
}

# chemistry family keywords, ordered: the first family found wins
CHEMISTRY_FAMILIES: dict[str, tuple[str, ...]] = {
    "NMC": ("nmc", "linio", "lini", "ni0.8", "ni0.83", "nmc811", "nmc 811"),
    "NCA": ("nca", "linico"),
    "LFP": ("lfp", "lifepo4", "lifepo"),
    "LCO": ("lco", "lico", "lithium cobalt", "licoo2"),
    "LMO": ("lmo", "limo"),
    "Li-metal": ("li-metal", "li metal", "lithium metal", "li–metal", "anode-free"),
    "graphite": ("graphite", "gr–", "siOx", "siox", "silicon"),
}

# electrode-side keywords (positive/negative) used for the compatibility note
POSITIVE_KEYWORDS: tuple[str, ...] = ("positive", "cathode", "nmc", "lco", "lmo", "lfp", "nca")
NEGATIVE_KEYWORDS: tuple[str, ...] = ("negative", "anode", "graphite", "siOx", "siox", "li-metal")


# cell identifiers that distinguish one build from another
CELL_TOKEN_RE = re.compile(
    r"\b(lg\s?m50|lgnm50|inr\s?21700|21700|18650|2032|coin cell|coin-cell"
    r"|three-electrode|three electrode|two-electrode|pouch|cylindrical|samsung"
    r"|laboratory cell|lab cell|half[- ]cell|full cell)\b",
    re.IGNORECASE,
)


def cell_tokens(text: str | None) -> tuple[str, ...]:
    """Cell-identifier tokens found in a free-text condition."""
    if not text:
        return ()
    out: list[str] = []
    for m in CELL_TOKEN_RE.finditer(_normalise(text)):
        token = " ".join(m.group(0).split())
        if token not in out:
            out.append(token)
    return tuple(out)


# parameters whose value is a property of ONE cell build: a value measured on
# another cell is not transferable. Everything else (reference temperature,
# symmetry factors, generic constants) is cell-independent and must not be
# blocked by a cell mismatch.
CELL_SPECIFIC_PATTERNS: tuple[str, ...] = (
    "thickness",
    "porosity",
    "area",
    "radius",
    "current collector",
    "current_collector",
    "separator",
    "volume fraction",
    "active_material_volume_fraction",
    "cell area",
    "cell_electrode_width",
    "cell_electrode_height",
    "current_function",
    "electrode_conductivity",
    "electrode_specific_heat_capacity",
    "electrode_thermal_conductivity",
    "grain size",
    "coating",
    "loading",
)


# parameter families: an electrolyte-level parameter is decided by the
# electrolyte, not by the electrode chemistry (a graphite/NMC cell and an
# NMC111/graphite cell can share an electrolyte while sharing nothing else).
ELECTROLYTE_FAMILY_PATTERNS: tuple[str, ...] = (
    "transference",
    "electrolyte_diffusivity",
    "electrolyte_conductivity",
    "electrolyte_bruggeman",
    "bruggeman_electrolyte",
    "electrolyte_",
    "_electrolyte",
)


def parameter_family(parameter: str) -> str:
    """``"electrolyte"`` or ``"electrode"`` (the deciding condition family)."""
    p = _normalise(parameter)
    if any(pattern in p for pattern in ELECTROLYTE_FAMILY_PATTERNS):
        return "electrolyte"
    return "electrode"


def is_cell_specific(parameter: str) -> bool:
    """True when the parameter belongs to one specific cell build."""
    p = _normalise(parameter)
    return any(pattern in p for pattern in CELL_SPECIFIC_PATTERNS)


# Chemistry-specific parameters: their physical meaning depends on the active
# material (electrode OCP / kinetics / solid diffusion / microstructure and the
# SEI that forms on the negative electrode). Approved by the project owner.
# Generic thermal, electrolyte, separator and current-collector constants are
# deliberately NOT included, even when the registry's condition text mentions
# the source cell's chemistry.
CHEMISTRY_SPECIFIC_PARAMETERS: frozenset[str] = frozenset({
    # positive electrode
    "pos_electrode_ocp", "pos_entropic_change", "pos_exchange_current_density",
    "pos_particle_diffusivity", "pos_particle_radius", "pos_bruggeman_electrode",
    "positive_electrode_density", "positive_electrode_double_layer_capacity",
    "positive_electrode_reaction_driven_lam_factor",
    # negative electrode
    "neg_electrode_ocp", "neg_entropic_change", "neg_exchange_current_density",
    "neg_particle_diffusivity", "neg_particle_radius", "neg_bruggeman_electrode",
    "negative_electrode_density", "negative_electrode_double_layer_capacity",
    "negative_electrode_reaction_driven_lam_factor",
    # SEI (on the negative active material)
    "sei_open_circuit_potential", "sei_reaction_exchange_current_density",
    "sei_lithium_interstitial_diffusivity", "sei_solvent_diffusivity",
    # active-material thermodynamics and kinetics (rubric v4): these depend on
    # the chemistry, not on the specific cell build.
    "pos_initial_concentration", "neg_initial_concentration",
    "pos_max_concentration", "neg_max_concentration",
    "pos_activation_energy", "neg_activation_energy",
    "pos_reaction_rate", "neg_reaction_rate",
    "pos_charge_transfer_coefficient", "neg_charge_transfer_coefficient",
})


def is_chemistry_specific(parameter: str) -> bool:
    """True when the value only applies to the chemistry it was measured on."""
    return _normalise(parameter) in CHEMISTRY_SPECIFIC_PARAMETERS


# Build-material variant properties (owner decision recorded 2026-12-13 in
# docs/STEP4_TRANSFER_REVIEW.md). These are *measured* properties of the LG
# M50 bi-component graphite-SiOx negative active material (10 wt% SiOx):
# activation energy, electrode Bruggeman coefficient, particle diffusivity and
# reaction rate. A silicon-oxide-doped graphite is a different active material
# from plain graphite (different diffusivity, kinetics and microstructure), so
# a value measured on the SiOx variant does not transfer to a graphite-only
# target unless the target states the same variant.
#
# Deliberately NOT included:
# - `neg_electrode_ocp` and `neg_exchange_current_density`: the installed
#   Prada2013 target set itself adopts the Chen2020 LG M50 graphite functions
#   for exactly these keys (verified by introspection of PyBaMM 26.8.0.0,
#   2026-12-13), so USE is the target's own documented parameterisation.
# - zero-assumptions and topology (`contact_resistance` 0 Ohm,
#   `neg_entropic_change` 0 V.K-1, `negative_electrode_reaction_driven_lam_factor`
#   0 m3.mol-1, `number_of_cells_connected_in_series_to_make_a_battery` 1,
#   `number_of_electrodes_connected_in_parallel_to_make_a_cell` 1): these are
#   modelling assumptions / build topology, not measurements of the SiOx
#   material, and transfer as assumptions (labelled ASSUMED / FIX).
BUILD_MATERIAL_VARIANT_PARAMETERS: frozenset[str] = frozenset({
    "neg_activation_energy",
    "neg_bruggeman_electrode",
    "neg_particle_diffusivity",
    "neg_reaction_rate",
})

# Free-text tokens that mark the SiOx-doped active-material variant.
VARIANT_TOKENS: tuple[str, ...] = ("siox", "silicon", "si oxide", "si-oxide")


def has_material_variant_token(text: str | None) -> bool:
    """True when the text names the SiOx (silicon-oxide-doped) variant."""
    blob = _normalise(text)
    return any(token in blob for token in VARIANT_TOKENS)


@dataclass(frozen=True)
class CellFacts:
    """Facts recovered from a free-text condition blob."""

    cell_product: str | None
    format: str | None
    chemistry_families: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "cell_product": self.cell_product,
            "format": self.format,
            "chemistry_families": list(self.chemistry_families),
            "warnings": list(self.warnings),
        }


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", str(text).strip().lower())


def parse_cell_facts(*texts: str | None) -> CellFacts:
    """Recover (cell product, format, chemistry families) from condition text.

    Multiple texts (e.g. ``cell`` + ``chemistry`` + ``material``) are combined;
    the union of the chemistry families is returned.
    """
    blob = " | ".join(_normalise(t) for t in texts if t)
    warnings: list[str] = []

    product: str | None = None
    for candidate in CELL_PRODUCTS:
        if candidate in blob:
            product = "LG M50" if candidate in ("lg m50", "lgnm50", "m50") else candidate
            break

    fmt: str | None = None
    for label, keys in FORMAT_KEYWORDS.items():
        if any(k in blob for k in keys):
            fmt = label
            break

    families: list[str] = []
    for family, keys in CHEMISTRY_FAMILIES.items():
        if any(k in blob for k in keys) and family not in families:
            families.append(family)

    if not families:
        warnings.append("no chemistry family recognised in conditions")
    if product is None:
        warnings.append("no cell product recognised in conditions")

    return CellFacts(
        cell_product=product,
        format=fmt,
        chemistry_families=tuple(families),
        warnings=tuple(warnings),
    )


def same_chemistry_family(a: str, b: str) -> bool:
    """True when two family labels denote the same family."""
    return a == b
