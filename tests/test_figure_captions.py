"""Figure captions in captions.tex, so re-running a notebook can change them.

A figure's \\begin{figure} block is appended once and then belongs to the author, so a
caption written into it never changed again, whatever the notebook said. The caption now
lives in the section's captions.tex, tagged by the figure's stem and replaced on every
save, and the block pulls it in with \\ExecuteMetaData. Figures placed before that keep
their written-in caption until the author switches the \\caption line, one at a time;
these tests pin both halves, and the label check that stops a changed label= from
quietly splitting the prose and the manifest.

Everything here writes to tmp_path, with stub figures (see test_save_figure_backends).
"""
from pathlib import Path

import pytest

from doc_analysis import find_caption_reference, save_document_figure
from doc_analysis.save_figure import GENERATED_TEX_NAMES, figure_labels

LIBRARY = "Sections/Example/captions.tex"

LEGACY = """\\begin{figure}[H]
    \\centering
    \\includegraphics[width=\\width]{legacy.png}
    \\caption{Written in by hand.}
    \\label{Fig: legacy}
\\end{figure}
"""


class FakeMatplotlibFigure:
    """A figure with savefig and no write_image: all the saver asks of it."""

    def savefig(self, path, **kwargs):
        Path(path).write_bytes(b"\x89PNG\r\n\x1a\n")


@pytest.fixture
def section(tmp_path):
    """Sections/Example in a document repo, its one .tex holding a hand-captioned figure."""
    section = tmp_path / "repo" / "Sections" / "Example"
    section.mkdir(parents=True)
    (section / "example.tex").write_text(LEGACY, encoding="utf-8")
    return section


def save(section, name, **kwargs):
    return save_document_figure(name, fig=FakeMatplotlibFigure(), section=section,
                                html_dir=section.parent.parent / "figures_html", **kwargs)


def captions(section):
    return (section / "captions.tex").read_text(encoding="utf-8")


# --------------------------------------------------------------- new figures

def test_new_figure_caption_goes_to_the_library(section):
    save(section, "fresh.png", caption="First wording.")
    assert captions(section) == "%<*fresh>\nFirst wording.\n%</fresh>\n"


def test_new_figure_block_pulls_its_caption_from_the_library(section):
    save(section, "fresh.png", caption="First wording.")
    tex = (section / "example.tex").read_text(encoding="utf-8")
    assert f"%     \\caption{{\\ExecuteMetaData[{LIBRARY}]{{fresh}}}}" in tex
    assert "First wording." not in tex
    assert find_caption_reference(section, "fresh.png") == section / "example.tex"


def test_resaving_rewrites_the_caption_and_nothing_else(section):
    save(section, "fresh.png", caption="First wording.")
    tex_before = (section / "example.tex").read_text(encoding="utf-8")
    save(section, "fresh.png", caption="Second wording.")

    assert captions(section) == "%<*fresh>\nSecond wording.\n%</fresh>\n"
    assert (section / "example.tex").read_text(encoding="utf-8") == tex_before


def test_no_caption_writes_the_todo_placeholder(section):
    save(section, "fresh.png")
    assert "TODO: caption" in captions(section)


def test_the_library_is_never_a_target_for_a_block(section):
    """With captions.tex beside it, the section's one .tex is still unambiguous."""
    assert "captions.tex" in GENERATED_TEX_NAMES
    save(section, "first.png", caption="One.")
    save(section, "second.png", caption="Two.")  # would raise if captions.tex counted
    assert "second" in (section / "example.tex").read_text(encoding="utf-8")


def test_tex_false_writes_no_caption_for_an_unplaced_figure(section):
    """tex=False appends no block, so a captions.tex entry would be an orphan nothing pulls in."""
    save(section, "fresh.png", caption="Unplaced.", tex=False)
    assert not (section / "captions.tex").exists()


def test_tex_false_still_updates_a_library_caption(section):
    """A block already pulling from captions.tex is updated whatever tex= says."""
    save(section, "fresh.png", caption="First wording.")
    save(section, "fresh.png", caption="Second wording.", tex=False)
    assert captions(section) == "%<*fresh>\nSecond wording.\n%</fresh>\n"


# --------------------------------------------------------------- phasing

def test_hand_captioned_figure_is_left_alone(section):
    save(section, "legacy.png", caption="The notebook's wording.")
    assert not (section / "captions.tex").exists()
    assert (section / "example.tex").read_text(encoding="utf-8") == LEGACY


def test_switching_one_figure_over_takes_the_notebook_caption(section):
    tex = section / "example.tex"
    tex.write_text(LEGACY.replace("\\caption{Written in by hand.}",
                                  f"\\caption{{\\ExecuteMetaData[{LIBRARY}]{{legacy}}}}"),
                   encoding="utf-8")
    before = tex.read_text(encoding="utf-8")
    save(section, "legacy.png", caption="The notebook's wording.")

    assert captions(section) == "%<*legacy>\nThe notebook's wording.\n%</legacy>\n"
    assert tex.read_text(encoding="utf-8") == before


# --------------------------------------------------------------- labels

def test_figure_labels_reads_live_and_commented_blocks(section):
    save(section, "fresh.png", label="fresh")  # appended commented
    assert figure_labels(section, "legacy.png") == [(section / "example.tex", "legacy")]
    assert figure_labels(section, "fresh.png") == [(section / "example.tex", "fresh")]


def test_a_changed_label_raises_before_anything_is_written(section):
    with pytest.raises(ValueError, match="labelled 'Fig: legacy'.*label='legacy'"):
        save(section, "legacy.png", label="renamed")
    assert not (section / "Figures" / "legacy.png").exists()
    assert not (section.parent.parent / "figures_html" / "figures_manifest.json").exists()


def test_the_default_label_is_checked_too(section):
    """No label= means the stem; a block labelled otherwise is still a mismatch."""
    (section / "example.tex").write_text(LEGACY.replace("Fig: legacy", "Fig: other"),
                                         encoding="utf-8")
    with pytest.raises(ValueError, match="'Fig: other'"):
        save(section, "legacy.png")


def test_the_same_label_passes(section):
    save(section, "legacy.png", label="legacy")
    assert (section / "Figures" / "legacy.png").exists()
