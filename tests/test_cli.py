import sys
from argparse import Namespace
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from lib.cli import apply_data_path, parse_args, resolve_script_path  # noqa: E402
from lib.manifest_parser import (  # noqa: E402
    parse_manifests_config,
    process_manifest_script,
)


def test_generate_architecture_defaults_to_evidence_gated_merge(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "generate-architecture", "--platform", "rhoai.next"],
    )

    args = parse_args()

    assert args.evidence_gated_merge is True
    assert args.structured_synthesis is False
    assert args.structured_inputs is None
    assert args.structured_total_calls == 3
    assert args.structured_evidence_followups == 1
    assert args.structured_repairs == 1
    assert args.structured_refresh is False


def test_generate_architecture_accepts_bounded_structured_opt_in(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "generate-architecture",
            "--platform",
            "rhoai.next",
            "--structured-synthesis",
            "--structured-inputs",
            "parent.json",
            "--structured-total-calls",
            "5",
            "--structured-evidence-followups",
            "2",
            "--structured-repairs",
            "2",
            "--structured-refresh",
        ],
    )

    args = parse_args()

    assert args.structured_synthesis is True
    assert args.structured_inputs == "parent.json"
    assert args.structured_total_calls == 5
    assert args.structured_evidence_followups == 2
    assert args.structured_repairs == 2
    assert args.structured_refresh is True


def test_generate_architecture_allows_legacy_merge_opt_out(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "generate-architecture",
            "--platform",
            "rhoai.next",
            "--no-evidence-gated-merge",
        ],
    )

    args = parse_args()

    assert args.evidence_gated_merge is False


def test_all_defaults_to_evidence_gated_merge(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "all", "--platform", "rhoai.next"],
    )

    args = parse_args()

    assert args.evidence_gated_merge is True


def test_all_allows_legacy_merge_opt_out(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "all",
            "--platform",
            "rhoai.next",
            "--no-evidence-gated-merge",
        ],
    )

    args = parse_args()

    assert args.evidence_gated_merge is False


def test_pipeline_accepts_repeated_phases_components_and_repos(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "pipeline",
            "--platform",
            "rhoai.next",
            "--phase",
            "static-analysis",
            "--phase",
            "generate-architecture",
            "--component",
            "models-as-a-service",
            "--component",
            "eval-hub",
            "--repo",
            "red-hat-data-services/llm-d-inference-scheduler",
            "--max-concurrent",
            "2",
            "--force",
        ],
    )

    args = parse_args()

    assert args.command == "pipeline"
    assert args.phase == ["static-analysis", "generate-architecture"]
    assert args.component == ["models-as-a-service", "eval-hub"]
    assert args.repo == ["red-hat-data-services/llm-d-inference-scheduler"]
    assert args.max_concurrent == 2
    assert args.force is True
    assert args.evidence_gated_merge is True


def test_generate_index_has_offline_local_defaults(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "generate-index", "--platform", "rhoai.next"],
    )

    args = parse_args()

    assert args.command == "generate-index"
    assert args.architecture_dir == "architecture"
    assert args.platforms_file == "platforms.yaml"
    assert args.overlays_dir == "overlays"
    assert not hasattr(args, "harness")


def test_pipeline_accepts_generate_index_as_explicit_phase(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "pipeline",
            "--platform",
            "rhoai.next",
            "--phase",
            "generate-architecture",
            "--phase",
            "generate-index",
            "--component",
            "example",
        ],
    )

    args = parse_args()

    assert args.phase == ["generate-architecture", "generate-index"]


def test_pipeline_accepts_codex_harness_and_codex_model(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "pipeline",
            "--platform",
            "rhoai-3.6-ea.2",
            "--phase",
            "fetch",
            "--phase",
            "discover-components",
            "--harness",
            "codex",
            "--model",
            "gpt-5.3-codex",
        ],
    )

    args = parse_args()

    assert args.harness == "codex"
    assert args.model == "gpt-5.3-codex"


def test_codex_harness_uses_configured_model_by_default(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "discover-components",
            "--platform",
            "rhoai-3.6-ea.2",
            "--harness",
            "codex",
        ],
    )

    args = parse_args()

    assert args.harness == "codex"
    assert args.model is None


def test_generate_architecture_accepts_claude_run_limits(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "generate-architecture",
            "--platform",
            "rhoai-3.6-ea.2",
            "--harness",
            "claude",
            "--model",
            "claude-opus-4-6",
            "--max-agent-turns",
            "50",
            "--max-budget-usd",
            "20",
        ],
    )

    args = parse_args()

    assert args.model == "claude-opus-4-6"
    assert args.max_agent_turns == 50
    assert args.max_budget_usd == 20.0


def test_pipeline_allows_evidence_gated_merge_opt_out(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "pipeline",
            "--platform",
            "rhoai.next",
            "--phase",
            "generate-architecture",
            "--no-evidence-gated-merge",
        ],
    )

    args = parse_args()

    assert args.evidence_gated_merge is False


ALL_SUBCOMMANDS = (
    ["fetch", "--platform", "rhoai.next"],
    ["parse-manifests", "--platform", "rhoai.next"],
    ["discover-components", "--platform", "rhoai.next"],
    ["static-analysis", "--platform", "rhoai.next"],
    ["generate-architecture", "--platform", "rhoai.next"],
    ["generate-platform-architecture"],
    ["generate-index", "--platform", "rhoai.next"],
    ["generate-diagrams"],
    ["check-eligibility", "--platform", "rhoai.next"],
    ["pipeline", "--platform", "rhoai.next", "--phase", "fetch"],
    ["all", "--platform", "rhoai.next"],
)


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """A complete data checkout: platforms.yaml and overlays/ present."""
    data = tmp_path / "data"
    (data / "overlays").mkdir(parents=True)
    (data / "platforms.yaml").write_text("{}\n")
    return data


# Per-subcommand expectation for every data location: ``True`` means the
# attribute must exist and follow --data-path; ``False`` means the subcommand
# must not expose it. ``checkouts_dir`` is the runtime-directory exception.
def _locations(*, overlays=False, architecture=True):
    return {
        "platforms_file": True,
        "overlays_dir": overlays,
        "architecture_dir": architecture,
    }


EXPECTED_LOCATIONS = {
    "fetch": _locations(architecture=False),
    "parse-manifests": _locations(architecture=False),
    "discover-components": _locations(),
    "static-analysis": _locations(),
    "generate-architecture": _locations(),
    "generate-platform-architecture": _locations(),
    "generate-index": _locations(overlays=True),
    "generate-diagrams": _locations(),
    "check-eligibility": _locations(),
    "pipeline": _locations(overlays=True),
    "all": _locations(overlays=True),
}
EXPECTED_CHECKOUTS_DIR = {
    "fetch": "checkouts",
    "parse-manifests": "checkouts",
    "discover-components": None,
    "pipeline": "checkouts",
}


def test_expectation_map_covers_every_subcommand():
    assert set(EXPECTED_LOCATIONS) == {argv[0] for argv in ALL_SUBCOMMANDS}


@pytest.mark.parametrize("argv", ALL_SUBCOMMANDS, ids=lambda a: a[0])
def test_data_path_rebases_unset_locations_on_every_subcommand(
    monkeypatch, data_dir: Path, argv
):
    monkeypatch.setattr(
        sys, "argv", ["main.py", *argv, "--data-path", str(data_dir)]
    )

    args = parse_args()

    assert args.data_path == str(data_dir)
    defaults = dict(
        platforms_file="platforms.yaml",
        overlays_dir="overlays",
        architecture_dir="architecture",
    )
    for attr, expected in EXPECTED_LOCATIONS[argv[0]].items():
        if expected:
            assert getattr(args, attr) == str(data_dir / defaults[attr]), attr
        else:
            assert not hasattr(args, attr), attr
    # Checkouts intentionally stay in the runtime directory.
    if argv[0] in EXPECTED_CHECKOUTS_DIR:
        assert args.checkouts_dir == EXPECTED_CHECKOUTS_DIR[argv[0]]
    else:
        assert not hasattr(args, "checkouts_dir")


@pytest.mark.parametrize("argv", ALL_SUBCOMMANDS, ids=lambda a: a[0])
def test_without_data_path_locations_keep_cwd_relative_defaults(
    monkeypatch, argv
):
    monkeypatch.setattr(sys, "argv", ["main.py", *argv])

    args = parse_args()

    assert args.data_path is None
    if argv[0] in {"generate-index", "pipeline", "all"}:
        assert args.platforms_file == "platforms.yaml"
        assert args.overlays_dir == "overlays"
    else:
        assert not hasattr(args, "platforms_file")
        assert not hasattr(args, "overlays_dir")
    if EXPECTED_LOCATIONS[argv[0]]["architecture_dir"]:
        assert args.architecture_dir == "architecture"
    else:
        assert not hasattr(args, "architecture_dir")


def test_explicit_location_flags_take_precedence_over_data_path(
    monkeypatch, data_dir: Path
):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "pipeline",
            "--platform",
            "rhoai.next",
            "--phase",
            "generate-index",
            "--data-path",
            str(data_dir),
            "--overlays-dir",
            "overlays",
            "--architecture-dir",
            "custom-arch",
        ],
    )

    args = parse_args()

    # An explicit value equal to the CWD default still counts as explicit.
    assert args.overlays_dir == "overlays"
    assert args.architecture_dir == "custom-arch"
    assert args.platforms_file == str(data_dir / "platforms.yaml")
    assert args.checkouts_dir == "checkouts"


def test_explicit_platforms_file_takes_precedence_over_data_path(
    monkeypatch, data_dir: Path
):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "generate-index",
            "--platform",
            "rhoai.next",
            "--data-path",
            str(data_dir),
            "--platforms-file",
            "other/platforms.yaml",
        ],
    )

    args = parse_args()

    assert args.platforms_file == "other/platforms.yaml"
    assert args.overlays_dir == str(data_dir / "overlays")
    assert args.architecture_dir == str(data_dir / "architecture")


def test_all_data_path_rebases_overlays_and_platforms(monkeypatch, data_dir: Path):
    monkeypatch.setattr(
        sys, "argv", ["main.py", "all", "--data-path", str(data_dir)]
    )

    args = parse_args()

    assert args.overlays_dir == str(data_dir / "overlays")
    assert args.platforms_file == str(data_dir / "platforms.yaml")
    assert args.architecture_dir == str(data_dir / "architecture")


def test_all_explicit_overlays_and_platforms_flags_win_over_data_path(
    monkeypatch, tmp_path: Path
):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "all",
            "--data-path",
            str(tmp_path),
            "--overlays-dir",
            "custom-overlays",
            "--platforms-file",
            "custom/platforms.yaml",
        ],
    )

    args = parse_args()

    assert args.overlays_dir == "custom-overlays"
    assert args.platforms_file == "custom/platforms.yaml"
    assert args.architecture_dir == str(tmp_path / "architecture")


def test_all_accepts_architecture_dir(monkeypatch):
    monkeypatch.setattr(
        sys, "argv", ["main.py", "all", "--architecture-dir", "custom-arch"]
    )

    args = parse_args()

    assert args.architecture_dir == "custom-arch"


def test_data_path_must_be_an_existing_directory(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "generate-diagrams", "--data-path", str(tmp_path / "missing")],
    )

    with pytest.raises(SystemExit):
        parse_args()


@pytest.mark.parametrize("value", ["", "   "])
def test_data_path_rejects_empty_value(monkeypatch, capsys, value):
    monkeypatch.setattr(
        sys, "argv", ["main.py", "generate-diagrams", "--data-path", value]
    )

    with pytest.raises(SystemExit):
        parse_args()

    assert "must not be empty" in capsys.readouterr().err


def test_data_path_without_platforms_yaml_fails_fast(
    monkeypatch, capsys, data_dir: Path
):
    (data_dir / "platforms.yaml").unlink()
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "generate-index", "--platform", "p", "--data-path", str(data_dir)],
    )

    with pytest.raises(SystemExit):
        parse_args()

    assert "no platforms.yaml" in capsys.readouterr().err


def test_data_path_without_overlays_dir_fails_fast(
    monkeypatch, capsys, data_dir: Path
):
    (data_dir / "overlays").rmdir()
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "generate-index", "--platform", "p", "--data-path", str(data_dir)],
    )

    with pytest.raises(SystemExit):
        parse_args()

    assert "no overlays/ directory" in capsys.readouterr().err


def test_explicit_flags_skip_existence_check_of_rebased_locations(
    monkeypatch, tmp_path: Path
):
    # An empty data checkout is fine when the user points every checked
    # location elsewhere; only rebased locations are validated.
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "generate-index",
            "--platform",
            "p",
            "--data-path",
            str(tmp_path),
            "--platforms-file",
            "elsewhere/platforms.yaml",
            "--overlays-dir",
            "elsewhere/overlays",
        ],
    )

    args = parse_args()

    assert args.platforms_file == "elsewhere/platforms.yaml"
    assert args.overlays_dir == "elsewhere/overlays"


def test_missing_architecture_dir_is_not_an_error(monkeypatch, data_dir: Path):
    # architecture/ is output; a fresh data checkout may not have it yet.
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "generate-diagrams", "--data-path", str(data_dir)],
    )

    args = parse_args()

    assert args.architecture_dir == str(data_dir / "architecture")


def test_apply_data_path_tolerates_namespaces_without_location_args():
    args = apply_data_path(Namespace(command="fetch", data_path=None))

    assert vars(args) == {"command": "fetch", "data_path": None}


def test_parse_manifests_config_extracts_components(tmp_path: Path):
    config = tmp_path / "manifests-config.yaml"
    config.write_text("""\
components:
  kserve:
    odh:
      repo: opendatahub-io/kserve
      ref: release-v0.17@abc123
      sourcePath: config
    rhoai:
      repo: red-hat-data-services/kserve
      ref: rhoai-3.5@def456
      sourcePath: kserve-module/config
ccmCharts:
  cert-manager-operator:
    rhoai:
      repo: red-hat-data-services/odh-gitops
      ref: rhoai-3.5@aaa111
      sourcePath: charts/dependencies/cert-manager-operator
""")
    components = parse_manifests_config(config, "rhoai")
    assert "kserve" in components
    assert components["kserve"].repo_org == "red-hat-data-services"
    assert components["kserve"].repo_name == "kserve"
    assert components["kserve"].ref == "rhoai-3.5@def456"
    assert components["kserve"].source_folder == "kserve-module/config"
    assert "cert-manager-operator" in components
    assert len(components) == 2


def test_parse_manifests_config_filters_by_platform(tmp_path: Path):
    config = tmp_path / "manifests-config.yaml"
    config.write_text("""\
components:
  kserve:
    odh:
      repo: opendatahub-io/kserve
      ref: main@abc123
      sourcePath: config
""")
    components = parse_manifests_config(config, "rhoai")
    assert len(components) == 0


def test_process_manifest_script_dispatches_to_yaml(tmp_path: Path):
    config = tmp_path / "manifests-config.yaml"
    checkout = tmp_path / "kserve"
    checkout.mkdir()
    config.write_text("""\
components:
  kserve:
    rhoai:
      repo: test-org/kserve
      ref: main@abc123
      sourcePath: config
""")
    components = process_manifest_script(
        str(config),
        platform="rhoai",
        checkouts_dir=str(tmp_path),
    )
    assert "kserve" in components
    assert components["kserve"].checkout_path == checkout


def test_process_manifest_script_dispatches_to_shell(tmp_path: Path):
    script = tmp_path / "get_all_manifests.sh"
    checkout = tmp_path / "kserve"
    checkout.mkdir()
    script.write_text("""\
declare -A RHOAI_COMPONENT_MANIFESTS=(
    ["kserve"]="test-org:kserve:main@abc123:config"
)
""")
    components = process_manifest_script(
        str(script),
        platform="rhoai",
        checkouts_dir=str(tmp_path),
    )
    assert "kserve" in components


def test_resolve_script_path_prefers_shell_script(tmp_path: Path):
    operator_dir = tmp_path / "checkouts" / "org.platform" / "rhods-operator"
    operator_dir.mkdir(parents=True)
    (operator_dir / "get_all_manifests.sh").write_text("#!/bin/bash\n")
    (operator_dir / "manifests-config.yaml").write_text("components: {}\n")
    result = resolve_script_path(
        platform="rhoai",
        org="org",
        suffix="platform",
        checkouts_dir=str(tmp_path / "checkouts"),
    )
    assert result.endswith("get_all_manifests.sh")


def test_resolve_script_path_falls_back_to_yaml(tmp_path: Path):
    operator_dir = tmp_path / "checkouts" / "org.platform" / "rhods-operator"
    operator_dir.mkdir(parents=True)
    (operator_dir / "manifests-config.yaml").write_text("components: {}\n")
    result = resolve_script_path(
        platform="rhoai",
        org="org",
        suffix="platform",
        checkouts_dir=str(tmp_path / "checkouts"),
    )
    assert result.endswith("manifests-config.yaml")


def test_parse_manifests_config_normalizes_versioned_platform(tmp_path: Path):
    config = tmp_path / "manifests-config.yaml"
    config.write_text("""\
components:
  kserve:
    rhoai:
      repo: red-hat-data-services/kserve
      ref: rhoai-3.6@abc123
      sourcePath: config
""")
    components = parse_manifests_config(config, "rhoai-3.6-ea.1")
    assert "kserve" in components
    assert components["kserve"].repo_org == "red-hat-data-services"


def test_find_component_checkouts_rejects_path_traversal(tmp_path: Path):
    from lib.manifest_parser import ComponentInfo, find_component_checkouts

    outside = tmp_path / "outside"
    outside.mkdir()
    checkouts = tmp_path / "checkouts"
    checkouts.mkdir()

    components = {
        "evil": ComponentInfo(
            key="evil",
            repo_org="org",
            repo_name="../../outside",
            ref="main",
            source_folder="config",
        ),
        "good": ComponentInfo(
            key="good",
            repo_org="org",
            repo_name="kserve",
            ref="main",
            source_folder="config",
        ),
    }
    (checkouts / "kserve").mkdir()
    result = find_component_checkouts(components, checkouts)
    assert "evil" not in result
    assert "good" in result
