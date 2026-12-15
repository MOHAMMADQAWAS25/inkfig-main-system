"""Exercise the same bootstrap code installed by the EC2 origin stack."""
from pathlib import Path
from textwrap import dedent
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

import pytest


def bootstrap(name: str) -> str:
    template = (Path(__file__).parents[1] / "ec2-origin.yaml").read_text(encoding="utf-8")
    script = template.split(f"cat > /opt/inkfig/{name}.py <<'PY'\n", 1)[1]
    return dedent(script.split("\n          PY\n", 1)[0])


@pytest.fixture
def policy() -> ModuleType:
    module = ModuleType("retention")
    exec(compile(bootstrap("retention"), "retention.py", "exec"), vars(module))
    return module


def release(root: Path, index: int) -> Path:
    path = root / f"{index:064x}"
    (path / "src").mkdir(parents=True)
    (path / "src/main.py").touch()
    return path


def test_launcher_wires_verified_cache_to_server() -> None:
    launcher = bootstrap("serve")
    compile(launcher, "serve.py", "exec")
    assert launcher.index("hashlib.file_digest") < launcher.index("retention.mark(candidate, 0)")
    assert launcher.index("candidate.rename(release)") < launcher.index("target=retention.after_start")
    assert "args=(server, release)" in launcher


def test_rollback_keeps_last_two_distinct_healthy_releases(tmp_path: Path, policy: ModuleType) -> None:
    a, b, c = [release(tmp_path, i) for i in (9, 7, 4)]
    for item in (a, b, c, c, a):
        policy.retain(item)
    assert set(tmp_path.iterdir()) == {a, b, c}
    d = release(tmp_path, 1)
    policy.mark(d, 0)
    with patch.object(policy, "healthy", return_value=True):
        policy.after_start(SimpleNamespace(started=True, should_exit=False), d)
    assert set(tmp_path.iterdir()) == {a, c, d}
    policy.retain(d)
    assert set(tmp_path.iterdir()) == {a, c, d}


@pytest.mark.parametrize("failure", [False, TimeoutError(), ValueError()])
def test_failed_health_never_prunes(tmp_path: Path, policy: ModuleType, failure: object) -> None:
    good = [release(tmp_path, i) for i in range(3)]
    for path in good:
        policy.retain(path)
    failed = release(tmp_path, 4)
    policy.mark(failed, 0)
    with patch.object(policy, "healthy", return_value=False,
                      side_effect=failure if isinstance(failure, Exception) else None):
        policy.after_start(SimpleNamespace(started=True, should_exit=False), failed)
    assert set(tmp_path.iterdir()) == {*good, failed}
    # A later successful start may discard the failed build, never a rollback slot.
    policy.retain(good[-1])
    assert set(tmp_path.iterdir()) == set(good)


def test_skip_unmanaged_and_invalid_entries(tmp_path: Path, policy: ModuleType) -> None:
    unmarked = release(tmp_path, 0)
    unrelated = tmp_path / "uploads"
    unrelated.mkdir()
    damaged = release(tmp_path, 1)
    (damaged / ".inkfig-release").write_text("invalid", encoding="ascii")
    active = release(tmp_path, 2)
    policy.retain(active)
    assert set(tmp_path.iterdir()) == {unmarked, unrelated, damaged, active}


@pytest.mark.parametrize("status,service,expected", [
    (200, "inkfig-main-system", True),
    (200, "other", False),
    (503, "inkfig-main-system", False),
])
def test_check_local_main_api(policy: ModuleType, status: int, service: str, expected: bool) -> None:
    connection = Mock()
    response = connection.getresponse.return_value
    response.status = status
    response.read.return_value = '{"service":"' + service + '","status":"ok"}'
    with patch.object(policy, "HTTPConnection", return_value=connection):
        assert policy.healthy() is expected
    connection.request.assert_called_once_with("GET", "/health")
    connection.close.assert_called_once()


def test_shutdown_skips_cleanup(policy: ModuleType, tmp_path: Path) -> None:
    with patch.object(policy, "retain") as prune:
        policy.after_start(SimpleNamespace(started=True, should_exit=True), release(tmp_path, 7))
        prune.assert_not_called()
