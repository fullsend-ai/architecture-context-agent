import importlib.util
import json
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


COMPONENT_MAP = _load_module(
    "validate_component_map_for_index",
    PROJECT_ROOT
    / ".claude/skills/discover-components/scripts/validate_component_map.py",
)


@pytest.mark.parametrize("integration_status", ["planned", "eventually", []])
def test_component_map_validator_checks_optional_index_status(
    tmp_path: Path, integration_status: object
):
    path = tmp_path / "component-map.json"
    component = {
        "key": "service",
        "repo_org": "example",
        "repo_name": "service",
        "repo_url": "https://example.test/example/service",
        "checkout_path": "checkouts/example/service",
        "has_architecture": False,
        "type": "service",
        "shipped": False,
        "architecturally_significant": True,
        "integration_status": integration_status,
    }
    path.write_text(
        json.dumps(
            {
                "metadata": {
                    "platform": "rhoai-test",
                    "discovery_method": "breadcrumb",
                    "discovered_at": "2026-09-05T00:00:00Z",
                    "total_repos_scanned": 1,
                    "components_discovered": 1,
                    "components_excluded": 0,
                },
                "components": {"service": component},
                "excluded": {},
            }
        )
    )

    errors = COMPONENT_MAP.validate(str(path))

    assert any("components.service.integration_status" in error for error in errors)
