import importlib
import subprocess
import sys


def test_core_gis_packages_importable() -> None:
    for pkg in ("osmnx", "geopandas", "shapely", "pyogrio", "pyarrow"):
        importlib.import_module(pkg)


def test_topology_and_fixture_scripts_pass() -> None:
    for script, args in (
        ("scripts/topology/audit_topology.py", ["--self-test"]),
        ("scripts/topology/check_algorithm_inputs.py", []),
    ):
        res = subprocess.run([sys.executable, script, *args], check=False)
        assert res.returncode == 0, f"{script} failed with {res.returncode}"
