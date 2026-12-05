import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from lib.phases import orchestration  # noqa: E402


def _component(key, repo_org, repo_name, repo_url=None):
    return SimpleNamespace(
        key=key,
        repo_org=repo_org,
        repo_name=repo_name,
        repo_url=repo_url or f"https://github.com/{repo_org}/{repo_name}",
    )


def test_resolve_pipeline_components_accepts_repo_selectors(monkeypatch):
    monkeypatch.setattr(
        orchestration,
        "read_component_map",
        lambda *args, **kwargs: {
            "models-as-a-service": _component(
                "models-as-a-service",
                "red-hat-data-services",
                "models-as-a-service",
            ),
            "llm-d-inference-scheduler": _component(
                "llm-d-inference-scheduler",
                "llm-d",
                "llm-d-inference-scheduler",
            ),
        },
    )
    args = SimpleNamespace(
        platform="rhoai.next",
        architecture_dir="architecture",
        component=["models-as-a-service"],
        repo=[
            "llm-d/llm-d-inference-scheduler",
            "models-as-a-service",
        ],
    )

    assert orchestration._resolve_pipeline_components(args) == [
        "models-as-a-service",
        "llm-d-inference-scheduler",
    ]


def test_pipeline_dispatches_component_scoped_phases_in_order(monkeypatch):
    calls = []

    async def fake_run_pipeline_phase(phase, phase_args):
        calls.append((phase, getattr(phase_args, "component", None)))

    monkeypatch.setattr(orchestration, "_run_pipeline_phase", fake_run_pipeline_phase)
    args = SimpleNamespace(
        platform="rhoai.next",
        phase=["static-analysis", "generate-architecture"],
        component=["models-as-a-service", "eval-hub"],
        repo=[],
        architecture_dir="architecture",
        checkouts_dir="checkouts",
        max_concurrent=1,
        force=True,
        skip_schemas=False,
        model="opus",
        log_dir="logs/pipeline/test/generate-architecture",
        version=None,
        evidence_gated_merge=True,
        tier="all",
        strace=False,
    )

    asyncio.run(orchestration.run_pipeline_phases(args))

    assert calls == [
        ("static-analysis", "models-as-a-service"),
        ("static-analysis", "eval-hub"),
        ("generate-architecture", "models-as-a-service"),
        ("generate-architecture", "eval-hub"),
    ]


def test_pipeline_lets_discovery_resolve_platform_checkout_dirs():
    args = SimpleNamespace(
        platform="rhoai-3.6-ea.2",
        architecture_dir="architecture",
        checkouts_dir="checkouts",
        max_concurrent=1,
        force=True,
        model="opus",
        harness="codex",
        strace=False,
    )

    phase_args = orchestration._pipeline_phase_args(
        args, "discover-components", None,
    )

    assert phase_args.checkouts_dir is None
    assert phase_args.harness == "codex"


def test_targeted_pipeline_runs_version_index_once_and_only_when_selected(
    monkeypatch,
):
    calls = []

    async def fake_run_pipeline_phase(phase, phase_args):
        calls.append((phase, getattr(phase_args, "component", None)))

    monkeypatch.setattr(orchestration, "_run_pipeline_phase", fake_run_pipeline_phase)
    args = SimpleNamespace(
        platform="rhoai.next",
        phase=["generate-architecture", "generate-index"],
        component=["one", "two"],
        repo=[],
        architecture_dir="architecture",
        checkouts_dir="checkouts",
        max_concurrent=1,
        force=False,
        model=None,
        harness="claude",
        log_dir="logs/test",
        version=None,
        evidence_gated_merge=True,
        tier="all",
        strace=False,
        platforms_file="platforms.yaml",
        overlays_dir="overlays",
    )

    asyncio.run(orchestration.run_pipeline_phases(args))

    assert calls == [
        ("generate-architecture", "one"),
        ("generate-architecture", "two"),
        ("generate-index", None),
    ]


def test_all_places_index_after_platform_and_before_diagrams(monkeypatch):
    calls = []

    def fake(name):
        async def run(_args):
            calls.append(name)

        return run

    monkeypatch.setattr(orchestration, "load_platform_config", lambda *_: {"orgs": []})
    monkeypatch.setattr(orchestration, "run_fetch_phase", fake("fetch"))
    monkeypatch.setattr(orchestration, "run_manifest_phase", fake("manifests"))
    monkeypatch.setattr(
        orchestration, "run_discover_components_phase", fake("discover")
    )
    monkeypatch.setattr(
        orchestration, "run_static_analysis_phase", fake("static-analysis")
    )
    monkeypatch.setattr(
        orchestration, "run_generate_architecture_phase", fake("architecture")
    )
    monkeypatch.setattr(
        orchestration,
        "run_generate_platform_architecture_phase",
        fake("platform"),
    )
    monkeypatch.setattr(orchestration, "run_generate_index_phase", fake("index"))
    monkeypatch.setattr(
        orchestration, "run_generate_diagrams_phase", fake("diagrams")
    )
    args = SimpleNamespace(
        platform="rhoai.next",
        org=None,
        suffix=None,
        branch=None,
        version=None,
        clean=False,
        force=False,
        harness="codex",
        model=None,
        pull=False,
        strace=False,
        max_concurrent=1,
        evidence_gated_merge=True,
        tier="all",
        no_diagrams=False,
        export_png=False,
    )

    asyncio.run(orchestration.run_all_phases(args))

    assert calls == [
        "fetch",
        "manifests",
        "discover",
        "static-analysis",
        "architecture",
        "platform",
        "index",
        "diagrams",
    ]


def _all_args(**overrides):
    values = dict(
        platform="rhoai.next",
        org=None,
        suffix=None,
        branch=None,
        version=None,
        clean=False,
        force=False,
        harness="claude",
        model=None,
        pull=False,
        strace=False,
        max_concurrent=1,
        evidence_gated_merge=True,
        tier="all",
        no_diagrams=False,
        export_png=False,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def _record_all_phases(monkeypatch):
    received = {}
    config_paths = []

    def fake_load_platform_config(platform, config_path="platforms.yaml"):
        config_paths.append(config_path)
        return {"orgs": []}

    def fake(name):
        async def run(phase_args):
            received[name] = phase_args

        return run

    monkeypatch.setattr(
        orchestration, "load_platform_config", fake_load_platform_config
    )
    for attr, name in (
        ("run_fetch_phase", "fetch"),
        ("run_manifest_phase", "manifests"),
        ("run_discover_components_phase", "discover"),
        ("run_static_analysis_phase", "static-analysis"),
        ("run_generate_architecture_phase", "architecture"),
        ("run_generate_platform_architecture_phase", "platform"),
        ("run_generate_index_phase", "index"),
        ("run_generate_diagrams_phase", "diagrams"),
    ):
        monkeypatch.setattr(orchestration, attr, fake(name))
    return received, config_paths


def test_all_routes_architecture_dir_and_data_files_to_every_phase(
    monkeypatch, tmp_path
):
    received, config_paths = _record_all_phases(monkeypatch)
    arch = str(tmp_path / "custom-arch")
    platforms = str(tmp_path / "platforms.yaml")
    overlays = str(tmp_path / "overlays")
    args = _all_args(
        architecture_dir=arch,
        platforms_file=platforms,
        overlays_dir=overlays,
    )

    asyncio.run(orchestration.run_all_phases(args))

    assert config_paths == [platforms]
    for name in (
        "discover",
        "static-analysis",
        "architecture",
        "platform",
        "index",
        "diagrams",
    ):
        assert received[name].architecture_dir == arch, name
    for name in (
        "fetch",
        "discover",
        "static-analysis",
        "architecture",
        "platform",
        "index",
    ):
        assert received[name].platforms_file == platforms, name
    assert received["index"].overlays_dir == overlays
    # Checkouts stay in the runtime directory.
    assert received["fetch"].checkouts_dir == "checkouts"
    assert received["manifests"].checkouts_dir == "checkouts"


def test_all_defaults_to_cwd_relative_locations(monkeypatch):
    received, config_paths = _record_all_phases(monkeypatch)

    asyncio.run(orchestration.run_all_phases(_all_args()))

    assert config_paths == ["platforms.yaml"]
    assert received["architecture"].architecture_dir == "architecture"
    assert received["diagrams"].architecture_dir == "architecture"
    assert received["index"].platforms_file == "platforms.yaml"
    assert received["index"].overlays_dir == "overlays"


def test_all_clean_step_uses_architecture_dir(monkeypatch, tmp_path):
    _record_all_phases(monkeypatch)
    arch = tmp_path / "custom-arch"
    platform_dir = arch / "rhoai.next"
    platform_dir.mkdir(parents=True)
    (platform_dir / "README.md").write_text("keep\n")
    (platform_dir / "component.md").write_text("generated\n")
    (platform_dir / "diagrams").mkdir()
    other = arch / "odh"
    other.mkdir()
    (other / "component.md").write_text("other platform\n")

    asyncio.run(
        orchestration.run_all_phases(
            _all_args(clean=True, architecture_dir=str(arch))
        )
    )

    assert sorted(p.name for p in platform_dir.iterdir()) == ["README.md"]
    assert (other / "component.md").exists()


def test_pipeline_routes_platforms_file_to_config_loading_phases():
    args = SimpleNamespace(
        platform="rhoai.next",
        architecture_dir="data/architecture",
        checkouts_dir="checkouts",
        platforms_file="data/platforms.yaml",
        overlays_dir="data/overlays",
        max_concurrent=1,
        force=False,
        model=None,
        harness="claude",
        strace=False,
        log_dir="logs/test",
    )

    for phase in (
        "fetch",
        "discover-components",
        "static-analysis",
        "generate-architecture",
        "generate-platform-architecture",
        "generate-index",
    ):
        phase_args = orchestration._pipeline_phase_args(args, phase, None)
        assert phase_args.platforms_file == "data/platforms.yaml", phase
    index_args = orchestration._pipeline_phase_args(args, "generate-index", None)
    assert index_args.architecture_dir == "data/architecture"
    assert index_args.overlays_dir == "data/overlays"


def test_fetch_phase_forwards_platforms_file(monkeypatch):
    from lib.phases import fetch as fetch_phase

    received = {}

    async def fake_fetch_repositories(**kwargs):
        received.update(kwargs)

    monkeypatch.setattr(fetch_phase, "fetch_repositories", fake_fetch_repositories)

    asyncio.run(
        fetch_phase.run_fetch_phase(
            SimpleNamespace(
                platform="rhoai.next",
                checkouts_dir="checkouts",
                platforms_file="data/platforms.yaml",
            )
        )
    )

    assert received["platforms_file"] == "data/platforms.yaml"
    assert received["checkouts_dir"] == "checkouts"


def test_platform_version_resolution_reads_routed_platforms_file(tmp_path):
    from lib.phases.platform import _resolve_version

    platforms = tmp_path / "platforms.yaml"
    platforms.write_text("rhoai-9.9:\n  version: '9.9-routed'\n")

    args = SimpleNamespace(
        platform="rhoai-9.9", version=None, platforms_file=str(platforms)
    )

    assert _resolve_version("rhoai-9.9", args) == "9.9-routed"


def _data_checkout(tmp_path):
    data = tmp_path / "data"
    (data / "overlays").mkdir(parents=True)
    (data / "platforms.yaml").write_text("{}\n")
    return data


def test_all_cli_data_path_reaches_index_phase_without_cwd_artifacts(
    monkeypatch, tmp_path
):
    from lib.cli import parse_args

    data = _data_checkout(tmp_path)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    received, config_paths = _record_all_phases(monkeypatch)
    monkeypatch.setattr(
        sys,
        "argv",
        ["main.py", "all", "--data-path", str(data), "--platform", "rhoai.next"],
    )

    asyncio.run(orchestration.run_all_phases(parse_args()))

    assert config_paths == [str(data / "platforms.yaml")]
    assert received["index"].overlays_dir == str(data / "overlays")
    assert received["index"].platforms_file == str(data / "platforms.yaml")
    assert received["index"].architecture_dir == str(data / "architecture")
    assert not (cwd / "architecture").exists()


def test_pipeline_cli_data_path_reaches_index_phase_without_cwd_artifacts(
    monkeypatch, tmp_path
):
    from lib.cli import parse_args

    data = _data_checkout(tmp_path)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    received = {}

    async def fake_run_pipeline_phase(phase, phase_args):
        received[phase] = phase_args

    monkeypatch.setattr(orchestration, "_run_pipeline_phase", fake_run_pipeline_phase)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "pipeline",
            "--data-path",
            str(data),
            "--platform",
            "rhoai.next",
            "--phase",
            "generate-index",
        ],
    )

    asyncio.run(orchestration.run_pipeline_phases(parse_args()))

    index_args = received["generate-index"]
    assert index_args.overlays_dir == str(data / "overlays")
    assert index_args.platforms_file == str(data / "platforms.yaml")
    assert index_args.architecture_dir == str(data / "architecture")
    assert not (cwd / "architecture").exists()


def test_clean_tolerates_missing_architecture_root(monkeypatch, tmp_path):
    _record_all_phases(monkeypatch)
    missing = tmp_path / "no-architecture-yet"

    asyncio.run(
        orchestration.run_all_phases(
            _all_args(clean=True, architecture_dir=str(missing))
        )
    )

    assert not missing.exists()
