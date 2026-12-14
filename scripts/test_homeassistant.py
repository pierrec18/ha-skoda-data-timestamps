"""Run actual Core integration tests with socket isolation."""

import os
import sys
from pathlib import Path

os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import homeassistant  # noqa: F401, E402
import pytest  # noqa: E402

raise SystemExit(
    pytest.main(
        [
            "-q",
            "tests_ha",
            "-p",
            "pytest_asyncio.plugin",
            "-p",
            "pytest_socket",
            "-p",
            "pytest_cov",
            "--asyncio-mode=auto",
            "--disable-socket",
            "--allow-unix-socket",
            "--cov=custom_components.skoda_data_timestamps",
            "--cov-report=term-missing",
        ]
    )
)
