"""Verify the runtime package boundary inside the image being evaluated."""
import json
import sys
from importlib.metadata import distributions
from pathlib import Path


packages = sorted({dist.metadata["Name"].lower() for dist in distributions()})
test_only = sorted(set(packages) & {"pytest", "httpx", "pluggy", "iniconfig"})
test_files = [str(path) for path in (Path("/app/tests"), Path("/app/pytest.ini"))
              if path.exists()]
print(json.dumps({
    "python_packages": packages,
    "test_only_packages": test_only,
    "test_files": test_files,
}, indent=2))
sys.exit(bool(test_only or test_files))
