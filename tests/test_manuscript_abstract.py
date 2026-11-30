import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_manuscript_depth import abstract_words, defined_macros, printed_abstract  # noqa: E402


def test_abstract_counts_values_expanded_from_nested_macros():
    source = r"\newcommand{\countA}{12}\newcommand{\result}{\countA units}"
    abstract = r"Evidence reports \result{} and $\sigma=0.2$ \the\numexpr 2+3\relax."
    measured = abstract_words(printed_abstract(abstract, defined_macros(source)))
    assert measured == 7


def test_abstract_ignores_citation_and_reference_commands():
    abstract = r"A measured result \cite{one,two} is reported in Figure \ref{fig:one}."
    assert abstract_words(abstract) == 7
