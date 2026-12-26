"""`--layout`: run the whole suite inside one of the layouts a real checkout ends up in.

Whether a test passes can depend on where the checkout sits. The structure lookups
(`find_layout`, `find_host_layout`, `find_workspace_analysis`) read upward from the cwd
and from the recorded checkout, so a test that forgets to isolate itself reads whatever
surrounds the developer's checkout. #32 was that: two tests passed un-nested and failed
only in a checkout nested in a document, and nothing but a hand check found it.

    python -m pytest tests -q --layout standalone   # the checkout as cloned
    python -m pytest tests -q --layout nested       # inside a writing-hosts-analysis host
    python -m pytest tests -q --layout member       # an analysis member of a workspace

With `--layout`, the only test collected is `test_layouts.py`'s, which copies this
checkout into a pytest temp directory, builds the layout around the copy and runs the
suite there in a subprocess. Without it, that test is skipped and the suite is what it
always was.
"""
import pytest

LAYOUTS = ("standalone", "nested", "member")


def pytest_addoption(parser):
    parser.addoption(
        "--layout", choices=LAYOUTS, default=None,
        help="run the whole suite in a copy of this checkout placed in that layout "
             "(standalone, nested under a host document, or a workspace member)")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--layout") is None:
        return
    # Only the layout run itself: the rest of the suite is what it runs, in the copy.
    # Running it here as well would test this checkout's surroundings, not the layout's.
    keep = [item for item in items if item.get_closest_marker("layout_run")]
    deselected = [item for item in items if not item.get_closest_marker("layout_run")]
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = keep


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "layout_run: runs the suite in a built layout; selected by --layout")
