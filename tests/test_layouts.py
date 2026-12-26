"""The whole suite, run in a copy of this checkout placed in each layout it can sit in.

Selected by `--layout` (see conftest.py) and skipped without it. The three layouts are
the ones a real checkout ends up in, and each must give the same result:

- standalone: the checkout as cloned, nothing structural above it;
- nested: inside a host document whose `layout.toml` declares `writing-hosts-analysis`
  with `nested_dir` naming the checkout's directory (ADR 0002) — where #32's two tests
  failed;
- member: an analysis member of a `.claude/workspace.json` whose `documents` names a
  document beside it (ADR 0003).

Everything is under this test's tmp_path: the copy, the host or workspace around it, and
the inner run's own temp directories. Nothing touches the real checkout or what is above
it — which is the point, since what is above it is exactly what the layouts replace.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from doc_analysis.env import ENV_PATH_VAR
from doc_analysis.figure_config import CONFIG_ENV
from doc_analysis.save_figure import DOC_REPO_ENV, HTML_DIR_ENV

CHECKOUT = Path(__file__).resolve().parents[1]

#: Read by the package before or instead of the structure. A `DOC_REPO` exported in the
#: developer's shell (or loaded from this checkout's `.env` when the outer run imported
#: `doc_analysis`) would make every layout the same layout, or point a save at a real
#: document; the layout is meant to be the only thing that names one.
STRIPPED_ENV = (DOC_REPO_ENV, ENV_PATH_VAR, HTML_DIR_ENV, CONFIG_ENV)

#: Generous, so a slow Windows runner is not a failure, but finite: a hung inner run
#: should fail the job rather than hold it until the CI timeout.
INNER_TIMEOUT = 900


def checkout_files():
    """This checkout's files as git sees them: tracked plus untracked-but-not-ignored.

    The working tree rather than HEAD, so an uncommitted change is what gets tested. The
    ignore rules are what keep out `.env` (which may name a real document), `.venv/`,
    `outputs/`, `figures_html/` and a nested document repo — a separate repo that is
    gitignored here and would otherwise be copied in whole.
    """
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=CHECKOUT, capture_output=True, check=True, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError) as error:
        pytest.fail(f"--layout copies the checkout by `git ls-files`, which failed in "
                    f"{CHECKOUT}: {error}. Run it from a git checkout.")
    names = [name for name in listed.stdout.decode("utf-8").split("\0") if name]
    # --cached still lists a tracked file deleted in the working tree.
    return [name for name in names if (CHECKOUT / name).is_file()]


def copy_checkout(destination):
    for name in checkout_files():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(CHECKOUT / name, target)
    return destination


def make_document(path):
    """A document repo as the target-document tests build one: a `Sections/` tree."""
    section = path / "Sections" / "Results"
    section.mkdir(parents=True)
    (section / "results.tex").write_text("Prose.\n", encoding="utf-8")
    return path


def build_layout(layout, base):
    """Build `layout` under `base`; return the copied checkout's root."""
    name = CHECKOUT.name
    if layout == "standalone":
        return copy_checkout(base / name)
    if layout == "nested":
        host = make_document(base / "host")
        # The shape setup_nested.py's host side writes, and test_target_documents uses.
        (host / "layout.toml").write_text(
            f'layout = "writing-hosts-analysis"\nnested_dir = "{name}"\n', encoding="utf-8")
        return copy_checkout(host / name)
    if layout == "member":
        root = base / "workspace"
        make_document(root / "thesis")
        # The shape setup_workspace.py writes (test_target_documents.write_workspace).
        data = {
            "schema": 1, "name": "layout-run", "repo": "me/layout-run",
            "members": [
                {"dir": "thesis", "repo": "me/thesis", "kind": "document",
                 "name": "thesis"},
                {"dir": name, "repo": f"me/{name}", "kind": "analysis",
                 "documents": ["thesis"]},
            ],
        }
        (root / ".claude").mkdir(parents=True)
        (root / ".claude" / "workspace.json").write_text(json.dumps(data, indent=2),
                                                         encoding="utf-8")
        return copy_checkout(root / name)
    raise ValueError(f"unknown layout {layout!r}")


def inner_env(copy):
    env = {key: value for key, value in os.environ.items() if key not in STRIPPED_ENV}
    # The outer run imports doc_analysis from wherever it is installed — an editable
    # install points at the real checkout. Left so, the inner run would import that one,
    # and `checkout_root()` would hand the structure lookups the real checkout's
    # surroundings: the layout built here would never be read.
    env["PYTHONPATH"] = os.pathsep.join(
        filter(None, [str(copy / "src"), os.environ.get("PYTHONPATH")]))
    return env


@pytest.mark.layout_run
def test_the_suite_passes_in_the_layout(request, tmp_path):
    """Each layout gives the suite's result un-nested. Guards against a test that reads the
    structure around the checkout instead of its own fixture — #32, which failed only
    nested and was found by hand."""
    layout = request.config.getoption("--layout")
    if layout is None:
        pytest.skip("pass --layout standalone|nested|member to run the suite in a layout")

    copy = build_layout(layout, (tmp_path / "layout").resolve())
    env = inner_env(copy)

    imported = subprocess.run(
        [sys.executable, "-c", "import doc_analysis; print(doc_analysis.__file__)"],
        cwd=copy, env=env, capture_output=True, encoding="utf-8",
        stdin=subprocess.DEVNULL)
    assert imported.returncode == 0, imported.stderr
    assert Path(imported.stdout.strip()).resolve().is_relative_to(copy), (
        f"the inner run would import {imported.stdout.strip()}, not the copy in {copy}: "
        f"the layout would not be what is tested")

    # --basetemp keeps the inner run's tmp_paths under this test's own, outside the
    # layout, and out of the shared pytest-of-<user> directory whose rotation could
    # otherwise remove the outer run's.
    inner = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider",
         f"--basetemp={tmp_path / 'inner'}"],
        cwd=copy, env=env, capture_output=True, encoding="utf-8", errors="replace",
        stdin=subprocess.DEVNULL, timeout=INNER_TIMEOUT)
    report = inner.stdout + inner.stderr
    print(report)
    assert inner.returncode == 0, (
        f"the suite fails in the {layout} layout ({copy}), exit {inner.returncode}:\n"
        f"{report[-6000:]}")
