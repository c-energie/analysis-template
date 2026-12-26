"""One save_fig / save_table pair (and optionally save_value), shared by every notebook.

Each notebook used to carry its own copy of these closures plus a SAVE_FIGURES constant.
That put the same eight lines in eight places and made the on/off decision a source edit.
Here the pair is built once and bound to the notebook's section, so a cell still reads::

    save_fig(fig, "coverage_timeline.png", hover_fields=["dwelling", "stream"])
    save_fig(fig, "coverage_detail.png", documents=["paper"])   # one target only

and whether that writes anything is decided by figures_config.toml (see figure_config).
A notebook that feeds only some of its analysis's documents passes documents= to
notebook_savers once instead, and every call defaults to it.

Section, notebook and tex stay declared at the top of the notebook: they say where a
figure belongs, which is part of what the notebook *is*, whereas the config says whether
this particular run should write it.

Note the two senses of "section" that meet here, and are kept apart by name: `section` is
the division of the document (a directory under $DOC_REPO/Sections), while
`config_section` is the TOML table in figures_config.toml, keyed by notebook stem.
"""

import warnings

from doc_analysis.figure_config import FIGURES, TABLES, VALUES, entry_name, is_enabled
from doc_analysis.save_figure import save_document_figure
from doc_analysis.save_table import save_document_table
from doc_analysis.save_value import check_value_name, save_document_value


def notebook_savers(section=None, notebook=None, tex=None, config_section=None,
                    config_path=None, chapter=None, values=False, documents=None):
    """Return (save_fig, save_table) bound to one notebook's section.

    values=True returns (save_fig, save_table, save_value) instead. It is opt-in so that
    every notebook already unpacking two savers keeps working unchanged.

    section is the path under $DOC_REPO/Sections, notebook the .ipynb filename (it is
    recorded in the figure manifest), and tex names the section .tex file that should
    receive a commented reference when an artefact is not referenced yet — required in
    sections holding several .tex files, which otherwise raise rather than guess.
    config_section is the figures_config.toml table, defaulting to the notebook's stem.

    Neither helper forces tex=False any more: appending is gated on the section not
    already referencing the artefact, so a re-save cannot produce a duplicate block.

    Each saver writes into every target document of this analysis — several, for a
    workspace analysis attached to several — and takes documents=["<name>", ...] to
    narrow one call to a subset of them (see save_document_figure). A call without it
    behaves exactly as it always has.

    documents= here is the same choice made once for the whole notebook: it becomes the
    default of every saver returned, so a notebook that feeds only one of its analysis's
    documents names it at the top instead of on every call. Without it, nothing changes.
    A per-call documents= overrides it — documents=None on a call writes to every target
    again. It narrows exactly as the per-call argument does and is checked at the first
    save, not here: resolving the targets now would make the setup cell fail for a
    misconfiguration only a save needs to report.

    chapter= is the pre-rename spelling of section=; it still works and warns. The old
    `section=` argument — which meant the config table, not the document division — is
    now `config_section=`, so a call passing the old `section=` positionally or by
    keyword now names the document division instead. That is the one change here that
    cannot be detected at runtime: both spellings take a plain string.
    """
    if chapter is not None:
        if section is not None:
            raise TypeError("pass either section= or chapter=, not both")
        warnings.warn("chapter= is deprecated; use section=.",
                      DeprecationWarning, stacklevel=2)
        section = chapter
    if section is None:
        raise TypeError("notebook_savers() needs section= (the path under "
                        "$DOC_REPO/Sections)")
    if notebook is None:
        raise TypeError("notebook_savers() needs notebook= (the .ipynb filename)")

    _refuse_placeholder("section", section)
    _refuse_placeholder("notebook", notebook)
    config_section = config_section if config_section is not None else entry_name(notebook)

    def save_fig(fig, name, hover_fields=None, **kwargs):
        """Write the section PNG and the interactive export, if the config allows it."""
        _refuse_placeholder("figure name", name)
        if not is_enabled(config_section, name, FIGURES, path=config_path):
            return None
        kwargs.setdefault("tex", tex)
        kwargs.setdefault("documents", documents)
        return save_document_figure(name, fig=fig, section=section, notebook=notebook,
                                  hover_fields=hover_fields, **kwargs)

    def save_table(df, name, caption=None, **kwargs):
        """Write a DataFrame into the section's tables.tex, if the config allows it."""
        _refuse_placeholder("table name", name)
        if not is_enabled(config_section, name, TABLES, path=config_path):
            return None
        kwargs.setdefault("tex", tex)
        kwargs.setdefault("documents", documents)
        return save_document_table(df, name, caption=caption, section=section,
                                   notebook=notebook, **kwargs)

    def save_value(value, name, **kwargs):
        """Write a scalar into the section's values.tex as a macro, if the config allows it."""
        _refuse_placeholder("value name", name)
        # Before the config, which would otherwise record a swapped-in number as a key.
        check_value_name(name)
        if not is_enabled(config_section, name, VALUES, path=config_path):
            return None
        kwargs.setdefault("tex", tex)
        kwargs.setdefault("documents", documents)
        return save_document_value(name, value, section=section, notebook=notebook,
                                   **kwargs)

    if values:
        return save_fig, save_table, save_value
    return save_fig, save_table


def _refuse_placeholder(what, value):
    """Raise on a <<...>> token left over from notebooks/_template.ipynb.

    Checked before the config, because an unfilled name would otherwise be recorded in
    figures_config.toml and saved as a real file called <<FIGURE>>.png.
    """
    if isinstance(value, str) and "<<" in value:
        raise ValueError(f"{what} {value!r} is a placeholder from the notebook template; "
                         f"replace it (notebook-skeleton fills section and notebook).")
