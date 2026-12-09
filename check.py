from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

root = Path(__file__).resolve().parent
spec = json.loads((root / "check.json").read_text(encoding="utf-8"))
command = [sys.executable if item == "{python}" else item for item in spec["command"]]
result = subprocess.run([*command, "sample.json"], cwd=root, check=True, capture_output=True, text=True)
report = json.loads(result.stdout)
assert all(report[key] == value for key, value in spec["expected"].items()), report
invalid = subprocess.run([*command, "check.json"], cwd=root, capture_output=True, text=True)
assert invalid.returncode == 2 and invalid.stderr, "Malformed input was accepted"

def run_case(values, *, error=None):
    with TemporaryDirectory() as directory:
        path = Path(directory) / "case.json"
        path.write_text(json.dumps(values), encoding="utf-8")
        result = subprocess.run([*command, str(path)], cwd=root, capture_output=True, text=True, timeout=30)
    if error is not None:
        assert result.returncode == 2 and error in result.stderr, result
        return None
    assert result.returncode == 0, result
    return json.loads(result.stdout)

directory = subprocess.run([*command, "."], cwd=root, capture_output=True, text=True, timeout=30)
assert directory.returncode == 2 and directory.stderr and "Unhandled exception" not in directory.stderr, directory

from math import isclose
network = 2
for _ in range(32):
    network = {"series": [network]}
result = run_case({"network": network, "volts": -4, "includePower": True})
assert result["equivalentOhms"] == 2 and result["amps"] == -2 and result["watts"] == 8, result
branch = result["branches"]
for _ in range(32):
    assert branch["kind"] == "series" and branch["watts"] == 8
    branch = branch["children"][0]
assert branch["kind"] == "resistor" and branch["watts"] == 8
run_case({"network": {"series": [network]}, "volts": 4}, error="Maximum nesting depth")
result = run_case({"network": {"series": [1, {"parallel": [4,4]}]}, "volts": 9, "includePower": True})
for branch in (result["branches"], result["branches"]["children"][1]):
    assert isclose(branch["watts"], sum(child["watts"] for child in branch["children"])), branch

print("Sample, invalid input, and regression checks passed.")
