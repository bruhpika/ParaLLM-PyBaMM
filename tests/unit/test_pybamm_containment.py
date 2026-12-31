"""Containment checks for direct PyBaMM imports and engine bridge wrappers."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "pybamm_closed_loop"
ENGINE_DIR = SRC / "pybamm_engine"

CONTAINED_MODULES = (
    SRC / "calibration" / "fitting.py",
    SRC / "calibration" / "synthetic.py",
    SRC / "registry" / "seed.py",
    SRC / "reporting" / "manifest.py",
)


def _direct_pybamm_imports(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "pybamm" or alias.name.startswith("pybamm."):
                    found.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            module = node.module or ""
            if module == "pybamm" or module.startswith("pybamm."):
                found.append((node.lineno, module))
    return found


def test_target_modules_import_no_pybamm_directly():
    offenders = {
        str(path.relative_to(ROOT)): _direct_pybamm_imports(path)
        for path in CONTAINED_MODULES
        if _direct_pybamm_imports(path)
    }
    assert offenders == {}


def test_no_module_outside_engine_imports_pybamm_directly():
    offenders = {}
    for path in sorted(SRC.rglob("*.py")):
        if ENGINE_DIR in path.parents:
            continue
        found = _direct_pybamm_imports(path)
        if found:
            offenders[str(path.relative_to(ROOT))] = found
    assert offenders == {}


@pytest.fixture(scope="module")
def pybamm_module():
    return pytest.importorskip("pybamm")


@pytest.mark.parametrize("model_name", ["DFN", "SPMe", "SPM"])
def test_build_model_by_name_matches_direct_constructor(pybamm_module, model_name):
    from pybamm_closed_loop.pybamm_engine import build_model_by_name

    wrapper = build_model_by_name(model_name)
    direct = getattr(pybamm_module.lithium_ion, model_name)()
    assert type(wrapper).__name__ == type(direct).__name__ == model_name
    assert wrapper.name == direct.name
    assert dict(wrapper.options) == dict(direct.options)


def test_parameter_values_wrappers_match_direct(pybamm_module):
    from pybamm_closed_loop.pybamm_engine import (
        installed_parameter_values,
        load_parameter_values,
    )

    wrapper = load_parameter_values("Chen2020")
    direct = pybamm_module.ParameterValues("Chen2020")
    assert type(wrapper).__name__ == type(direct).__name__ == "ParameterValues"
    assert list(wrapper.keys()) == list(direct.keys())

    mapping = installed_parameter_values("Chen2020")
    assert set(mapping) == set(direct.keys())
    for key in direct.keys():
        expected = direct[key]
        actual = mapping[key]
        if callable(expected):
            assert str(getattr(actual, "__name__", actual)) == str(
                getattr(expected, "__name__", expected)
            )
        else:
            assert actual == expected


def test_installed_pybamm_version_matches_installed_pin(pybamm_module):
    from pybamm_closed_loop.pybamm_engine import installed_pybamm_version

    assert pybamm_module.__version__ == "26.8.0.0"
    assert installed_pybamm_version() == pybamm_module.__version__


def test_build_experiment_matches_direct(pybamm_module):
    from pybamm_closed_loop.pybamm_engine import build_experiment

    steps = ["Discharge at 1C for 60 s", "Rest for 30 s"]
    wrapper = build_experiment(steps)
    direct = pybamm_module.Experiment(list(steps))
    assert type(wrapper).__name__ == type(direct).__name__ == "Experiment"
    assert wrapper.cycles == direct.cycles
    assert repr(wrapper) == repr(direct)


def test_build_solver_by_name_matches_direct(pybamm_module):
    from pybamm_closed_loop.pybamm_engine import build_solver_by_name

    wrapper = build_solver_by_name("idaklu", rtol=1e-6, atol=1e-6)
    direct = pybamm_module.IDAKLUSolver(rtol=1e-6, atol=1e-6)
    assert type(wrapper).__name__ == type(direct).__name__ == "IDAKLUSolver"
    assert wrapper.rtol == direct.rtol == 1e-6
    assert wrapper.atol == direct.atol == 1e-6


def test_build_simulation_from_parts_matches_direct(pybamm_module):
    from pybamm_closed_loop.pybamm_engine import (
        build_experiment,
        build_model_by_name,
        build_simulation_from_parts,
        load_parameter_values,
    )

    steps = ["Discharge at 1C for 60 s"]
    model = build_model_by_name("SPM")
    pv = load_parameter_values("Chen2020")
    wrapper = build_simulation_from_parts(
        model,
        parameter_values=pv,
        experiment=build_experiment(steps),
        solver=None,
        var_pts=None,
    )
    direct = pybamm_module.Simulation(
        model,
        parameter_values=pv,
        experiment=pybamm_module.Experiment(list(steps)),
        solver=None,
        var_pts=None,
    )
    assert type(wrapper).__name__ == type(direct).__name__ == "Simulation"
    assert wrapper.model.name == direct.model.name
    assert wrapper.experiment.cycles == direct.experiment.cycles
    assert list(wrapper.parameter_values.keys()) == list(direct.parameter_values.keys())
