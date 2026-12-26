"""The Codebook template against research-runner's Codebook contract.

research-runner's coding tool is a Codebook's only reader, and it refuses an
unknown key anywhere. A template that drifts from it stamps out Codebooks that
fail `research-runner check-codebook` the first night they are used, in a repo
far from here. These tests pin the template to the contract's key lists, both
ways: the template must use every contract key and field type (so it teaches
all of them), and nothing outside them (so it would not be refused).

`codebooks/_template/` is a copy of corpus-template's, for the Codebook that is
specific to one Paper's question and so lives in its analysis repo (#34). This
file is a copy of corpus-template's `tests/test_codebook_template.py` for the
same reason: the contract lists below must stay identical in both, or the two
templates drift apart with each repo's suite still green. A change to one
copy — template or lists — is made to the other in the same breath.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

TEMPLATE = Path(__file__).resolve().parent.parent / "codebooks" / "_template"

# --- The contract ------------------------------------------------------------
#
# Copied from research-runner's src/codebook.mts (research-runner#36; the
# decision is research-backlog#16), by way of corpus-template's test, which
# carries the same lists. research-runner owns them. When one changes there,
# change it here, in corpus-template, and in both templates, and name the other
# repos in each PR; these tests are how the template notices.
FRONT_MATTER_KEYS = ["version", "thresholds", "models", "unit_cap", "adjudicators", "faults"]
THRESHOLD_KEYS = ["min_gold", "min_alpha", "min_conformance", "max_human_rows"]
DEFAULT_THRESHOLDS = {"min_gold": 0.9, "min_alpha": 0.8, "min_conformance": 0.9, "max_human_rows": 50}
MIN_ALPHA_FLOOR = 0.667
MODEL_ROLES = ["primary", "second", "conformance"]
DEFAULT_MODELS = {"primary": "sonnet", "second": "opus", "conformance": "opus"}
MAX_UNIT_CAP = 2000
FAULTS_KEYS = ["off", "add"]
FAULT_ADD_KEYS = ["name", "rule"]
BASELINE_FAULTS = ["beyond-text", "invented-entity", "default-neutral", "missing-evidence", "opponent-as-author"]
FIELD_TYPES = ["category", "boolean", "number", "entity-id", "text"]
FIELD_KEYS = ["type", "required", "values", "description", "x-quality"]
SCHEMA_KEYS = ["fields", "description", "$comment"]

# The same patterns research-runner's reader applies, so a placeholder that
# would be refused there (a `<login>`, `version: 1`) is refused here first.
VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
DECIMAL = re.compile(r"^(0|[1-9][0-9]*)(\.[0-9]+)?$")
WHOLE = re.compile(r"^(0|[1-9][0-9]*)$")
LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
SLUG = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
FIELD_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
FRONT_MATTER = re.compile(r"^\ufeff?---[ \t]*\r?\n([\s\S]*?)\r?\n---[ \t]*(?:\r?\n|$)")


def read_front_matter() -> tuple[dict, str]:
    text = (TEMPLATE / "codebook.md").read_text(encoding="utf-8")
    m = FRONT_MATTER.match(text)
    assert m, "codebook.md must open with --- front matter ---"
    # BaseLoader keeps every scalar a string, as research-runner's failsafe
    # schema does: under the default loader `version: 1.10` would read as 1.1
    # and this test would check a value the real reader never sees.
    return yaml.load(m.group(1), Loader=yaml.BaseLoader), text[m.end():]


def read_schema() -> dict:
    return json.loads((TEMPLATE / "schema.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def front() -> dict:
    return read_front_matter()[0]


@pytest.fixture(scope="module")
def body() -> str:
    return read_front_matter()[1]


@pytest.fixture(scope="module")
def schema() -> dict:
    return read_schema()


def test_front_matter_uses_exactly_the_contract_keys(front):
    """A renamed or dropped key: the template would teach a Codebook research-runner refuses, or stop showing a key at all."""
    assert sorted(front) == sorted(FRONT_MATTER_KEYS)
    assert sorted(front["thresholds"]) == sorted(THRESHOLD_KEYS)
    assert sorted(front["models"]) == sorted(MODEL_ROLES)
    assert sorted(front["faults"]) == sorted(FAULTS_KEYS)
    assert front["faults"]["add"], "faults.add needs one example entry to show its shape"
    for fault in front["faults"]["add"]:
        assert sorted(fault) == sorted(FAULT_ADD_KEYS)


def test_front_matter_values_would_pass_research_runners_reader(front):
    """A placeholder in a shape the reader refuses: every stamped Codebook fails check-codebook until someone guesses why."""
    assert VERSION.match(front["version"]), front["version"]
    assert WHOLE.match(front["unit_cap"]) and 1 <= int(front["unit_cap"]) <= MAX_UNIT_CAP
    for login in front["adjudicators"]:
        assert LOGIN.match(login.removeprefix("@")), login
    for name in front["faults"]["off"]:
        assert name in BASELINE_FAULTS, name
    for fault in front["faults"]["add"]:
        assert SLUG.match(fault["name"]) and fault["name"] not in BASELINE_FAULTS, fault["name"]
        assert fault["rule"].strip() and "\n" not in fault["rule"].strip()


def test_template_thresholds_and_models_are_the_built_in_defaults(front):
    """The template writes the defaults out so a reader sees the bar; one that differs would quietly move every new Codebook's bar."""
    for key in THRESHOLD_KEYS:
        raw = front["thresholds"][key]
        assert (WHOLE if key == "max_human_rows" else DECIMAL).match(raw), (key, raw)
        assert float(raw) == DEFAULT_THRESHOLDS[key], key
    assert front["models"] == DEFAULT_MODELS
    assert int(front["unit_cap"]) == MAX_UNIT_CAP


def test_schema_uses_exactly_the_contract_keys_and_every_field_type(schema):
    """A renamed type or key: the template's fields would be refused, or one type would go untaught."""
    assert sorted(schema) == sorted(SCHEMA_KEYS)
    fields = schema["fields"]
    assert sorted({f["type"] for f in fields.values()}) == sorted(FIELD_TYPES)
    used = set()
    for name, field in fields.items():
        assert FIELD_NAME.match(name), name
        assert set(field) <= set(FIELD_KEYS), (name, sorted(set(field) - set(FIELD_KEYS)))
        used |= set(field)
    assert sorted(used) == sorted(FIELD_KEYS)


def test_schema_fields_follow_the_per_type_rules(schema):
    """values off a category, x-quality on text, or a missing required: each is refused by research-runner's reader."""
    for name, field in schema["fields"].items():
        assert isinstance(field["required"], bool), name
        if field["type"] == "category":
            values = field["values"]
            assert values and all(isinstance(v, str) and v.strip() for v in values), name
            assert len(set(values)) == len(values), name
        else:
            assert "values" not in field, name
        if "x-quality" in field:
            assert field["type"] != "text", name
            quality = field["x-quality"]
            assert set(quality) <= set(THRESHOLD_KEYS), name
            for key, value in quality.items():
                # JSON numbers, not strings: the reader refuses "0.9" in schema.json.
                assert isinstance(value, (int, float)) and not isinstance(value, bool), (name, key)
                if key == "min_alpha":
                    assert MIN_ALPHA_FLOOR <= value <= 1, name


def test_every_schema_field_has_a_section_in_the_body(schema, body):
    """A field with no definition is coded from its name alone, which is what the body exists to prevent."""
    for name in schema["fields"]:
        assert re.search(rf"^### {re.escape(name)}\b", body, re.M), name


def test_body_carries_the_authoring_headings(body):
    """The headings a Codebook author fills in; without them a new Codebook starts with definitions and no decision rules."""
    assert "## Fields" in body
    assert "#### Decision rules" in body
    assert "#### Worked example" in body


def test_how_to_read_the_scores_box_carries_the_numbers_and_citation(body):
    """The box is how a maintainer reads a run report; a lost number or citation leaves "0.74" meaning nothing to them."""
    box = body[body.index("## How to read the scores"):]
    # Read the blockquote as prose, so re-wrapping a line does not fail the test.
    box = " ".join(re.sub(r"^>[ \t]?", "", box, flags=re.M).split())
    for needle in [
        "Krippendorff's alpha",
        "1 is perfect",
        "0 is no better than chance",
        "0.80 is reliable",
        "0.667 to 0.80 is tentative",
        "*Content Analysis",
        "4th ed., 2019, ch. 12",
        "Gold score",
        "Conformance score",
        "Lowered threshold",
        "Below threshold",
    ]:
        assert needle in box, needle
