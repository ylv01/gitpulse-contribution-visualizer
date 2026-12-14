import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

import pytest

from app.github_client import GitHubClient, GitHubAPIError
from app.services import contributions
from scripts import generate_report


def run_report(monkeypatch, output, *options):
    monkeypatch.setenv("GITHUB_TOKEN", "test-only-token")
    monkeypatch.setattr(sys, "argv", [
        "generate_report", "--username", "octocat", "--output", str(output), *options,
    ])
    generate_report.main()


def test_action_renders_without_local_config(tmp_path, monkeypatch):
    class Today(date):
        @classmethod
        def today(cls):
            return cls(2026, 1, 5)

    calls = []

    async def fetch(client, username, first, last):
        assert client.token == "test-only-token"
        calls.append((first, last))
        return {
            "login": username, "avatarUrl": "", "url": "", "createdAt": "2025-12-01T00:00:00Z",
            "contributionsCollection": {
                "totalIssueContributions": 2, "contributionCalendar": {"weeks": []},
            },
        }

    monkeypatch.setattr(generate_report, "date", Today)
    monkeypatch.setattr(contributions, "date", Today)
    monkeypatch.setattr(GitHubClient, "fetch_period", fetch)
    output = tmp_path / "report.svg"
    run_report(monkeypatch, output)
    assert [first.isoformat() for first, _ in calls] == ["2025-07-10", "2025-12-08", "2025-12-01"]
    assert all(last == Today.today() for _, last in calls)
    root = ElementTree.parse(output).getroot()
    assert root.find(".//{*}animate") is not None
    assert "test-only-token" not in output.read_text(encoding="utf-8")
    calls.clear()
    run_report(monkeypatch, output, "--aggregation=month", "--trend-periods=3",
               "--heatmap-days=7", "--activity-scope=selected")
    assert [first.isoformat() for first, _ in calls] == ["2025-12-30", "2025-11-01"]
    assert "全部历史" not in output.read_text(encoding="utf-8")


def test_action_keeps_last_report_on_failure(tmp_path, monkeypatch):
    async def fail(*args):
        raise GitHubAPIError("unavailable")

    monkeypatch.setattr(GitHubClient, "fetch_period", fail)
    output = tmp_path / "report.svg"
    output.write_text("previous", encoding="utf-8")
    for options in [[], ["--trend-periods=0"], ["--heatmap-days=99999"]]:
        with pytest.raises(SystemExit, match="2"):
            run_report(monkeypatch, output, *options)
        assert output.read_text(encoding="utf-8") == "previous"


@pytest.mark.skipif(not shutil.which("bash") or not shutil.which("git"), reason="requires Bash and Git")
def test_publish_only_updates_the_report(tmp_path):
    script = Path(__file__).resolve().parents[2] / "automation" / "publish.sh"
    remote = tmp_path / "remote.git"
    svg = tmp_path / "report.svg"
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, env=env, text=True).strip()

    def publish():
        subprocess.run(["bash", script.as_posix(), svg.as_posix(), remote.as_posix()],
                       cwd=tmp_path, env=env, check=True)

    git("init", "--bare", "-b", "main", str(remote))
    svg.write_text("<svg/>", encoding="utf-8")
    publish()
    branch = "gitpulse-output"
    first = git("--git-dir", str(remote), "rev-parse", branch)
    publish()
    assert git("--git-dir", str(remote), "rev-parse", branch) == first
    git("clone", "-b", branch, str(remote), "other")
    (tmp_path / "other" / "keep").write_text("keep", encoding="utf-8")
    git("-C", "other", "add", "keep")
    git("-C", "other", "-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-m", "keep")
    git("-C", "other", "push", "origin", branch)
    svg.write_text("<svg>new</svg>", encoding="utf-8")
    publish()
    assert git("--git-dir", str(remote), "branch", "--format=%(refname:short)") == branch
    assert git("--git-dir", str(remote), "show", branch + ":gitpulse.svg") == "<svg>new</svg>"
    assert git("--git-dir", str(remote), "show", branch + ":keep") == "keep"
    assert git("--git-dir", str(remote), "rev-list", "--count", branch) == "3"
