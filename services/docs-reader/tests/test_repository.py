"""Tests for DocumentRepository — note gap detection and sorting.

Uses importlib to load the repository module since the package name
contains hyphens (not valid in Python import statements).
"""
import importlib
import sys
from pathlib import Path

import pytest

_project_root = str(Path(__file__).resolve().parent.parent.parent.parent)
if _project_root in sys.path:
    sys.path.remove(_project_root)
sys.path.insert(0, _project_root)
for _p in list(sys.path):
    if "docs-reader" in _p and _p != _project_root:
        sys.path.remove(_p)

_rep_mod = importlib.import_module("services.docs-reader.repositories.document")
DocumentRepository = _rep_mod.DocumentRepository


@pytest.fixture
def repo():
    return DocumentRepository


class TestExtractNumber:
    def test_plain_number(self, repo):
        assert repo._extract_number("4551") == 4551

    def test_with_text_suffix(self, repo):
        assert repo._extract_number("4551Emanuel") == 4551

    def test_with_hyphen(self, repo):
        assert repo._extract_number("9471-3") == 9471

    def test_none(self, repo):
        assert repo._extract_number(None) is None

    def test_no_digits(self, repo):
        assert repo._extract_number("ABC") is None


class TestFindMissingNotes:
    @pytest.fixture
    def fake_doc(self):
        class FakeDoc:
            def __init__(self, note_number):
                self.note_number = note_number
        return FakeDoc

    def test_no_gaps_consecutive(self, repo, fake_doc):
        docs = [fake_doc("4551"), fake_doc("4552"), fake_doc("4553")]
        assert repo.find_missing_notes(docs) == []

    def test_single_gap(self, repo, fake_doc):
        docs = [fake_doc("4551"), fake_doc("4552"), fake_doc("4554")]
        assert repo.find_missing_notes(docs) == ["4553"]

    def test_multiple_gaps(self, repo, fake_doc):
        docs = [fake_doc("1"), fake_doc("3"), fake_doc("5")]
        assert repo.find_missing_notes(docs) == ["2", "4"]

    def test_large_gap_ignored(self, repo, fake_doc):
        docs = [fake_doc("1"), fake_doc("100")]
        assert repo.find_missing_notes(docs) == []

    def test_gap_at_boundary(self, repo, fake_doc):
        docs = [
            fake_doc("10"),
            fake_doc(str(10 + repo.MAX_GAP)),
        ]
        expected = [str(n) for n in range(11, 10 + repo.MAX_GAP)]
        assert repo.find_missing_notes(docs) == expected

    def test_gap_beyond_boundary(self, repo, fake_doc):
        docs = [
            fake_doc("10"),
            fake_doc(str(10 + repo.MAX_GAP + 1)),
        ]
        assert repo.find_missing_notes(docs) == []

    def test_mixed_formats(self, repo, fake_doc):
        docs = [
            fake_doc("5441Emanuel"),
            fake_doc("5443 Jhon"),
            fake_doc("5445"),
        ]
        assert repo.find_missing_notes(docs) == ["5442", "5444"]

    def test_with_hyphen_same_prefix(self, repo, fake_doc):
        """9471-3 and 9471-10: same extracted number 9471 → no gap."""
        docs = [fake_doc("9471-3"), fake_doc("9471-10")]
        assert repo.find_missing_notes(docs) == []

    def test_different_series_far_apart(self, repo, fake_doc):
        """4551 and 9471-3: diff 4920 > MAX_GAP → no gap."""
        docs = [fake_doc("4551"), fake_doc("9471-3")]
        assert repo.find_missing_notes(docs) == []

    def test_different_series_near_numbers(self, repo, fake_doc):
        """Different prefixes with overlapping numbers → NO false positive."""
        docs = [
            fake_doc("G-001"),
            fake_doc("G-003"),
            fake_doc("N-002"),
            fake_doc("N-005"),
        ]
        assert repo.find_missing_notes(docs) == ["G-002", "N-003", "N-004"]

    def test_different_prefix_same_number(self, repo, fake_doc):
        """G-002 and N-002 are in different series → no false gap between them."""
        docs = [fake_doc("G-001"), fake_doc("G-002"), fake_doc("N-001"), fake_doc("N-002")]
        assert repo.find_missing_notes(docs) == []

    def test_zero_padded_series(self, repo, fake_doc):
        """Prefixed series with zero-padding maintain format."""
        docs = [fake_doc("S-001"), fake_doc("S-005")]
        assert repo.find_missing_notes(docs) == ["S-002", "S-003", "S-004"]

    def test_single_doc_returns_empty(self, repo, fake_doc):
        docs = [fake_doc("4551")]
        assert repo.find_missing_notes(docs) == []

    def test_empty_list(self, repo):
        assert repo.find_missing_notes([]) == []

    def test_none_note_number(self, repo, fake_doc):
        docs = [fake_doc(None), fake_doc("4552")]
        assert repo.find_missing_notes(docs) == []
