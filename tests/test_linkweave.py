"""Tests for linkweave."""
import json
import os
import sys
import tempfile
import unittest

# Add parent dir to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from linkweave import extract_repo_links, build_matrix, format_text, format_markdown


class TestExtractRepoLinks(unittest.TestCase):
    """Test extracting GitHub repo links from text."""

    def test_empty_text(self):
        self.assertEqual(extract_repo_links(""), set())

    def test_none_text(self):
        self.assertEqual(extract_repo_links(None), set())

    def test_single_link(self):
        text = "Check out https://github.com/owner/repo for details"
        self.assertEqual(extract_repo_links(text), {"owner/repo"})

    def test_multiple_links(self):
        text = "See https://github.com/a/b and https://github.com/c/d"
        self.assertEqual(extract_repo_links(text), {"a/b", "c/d"})

    def test_no_links(self):
        text = "This is plain text with no URLs"
        self.assertEqual(extract_repo_links(text), set())

    def test_www_prefix(self):
        text = "Visit www.github.com/owner/repo"
        self.assertEqual(extract_repo_links(text), {"owner/repo"})

    def test_duplicate_links(self):
        text = "Link: https://github.com/x/y and again https://github.com/x/y"
        self.assertEqual(extract_repo_links(text), {"x/y"})


class TestBuildMatrix(unittest.TestCase):
    """Test cross-reference matrix building."""

    def test_no_repos(self):
        result = build_matrix([])
        self.assertEqual(result["total_repos"], 0)
        self.assertEqual(result["matrix"], {})

    def test_single_repo(self):
        # Without fetching, should be in fetch_errors
        result = build_matrix(["nonexistent/neverland"])
        self.assertEqual(result["total_repos"], 1)
        self.assertIn("nonexistent/neverland", result["fetch_errors"])


class TestFormatText(unittest.TestCase):
    """Test text formatting."""

    def setUp(self):
        self.result = {
            "matrix": {
                "a/b": {"outbound_count": 2, "inbound_count": 1},
                "c/d": {"outbound_count": 0, "inbound_count": 0},
            },
            "orphans": ["c/d"],
            "islands": ["c/d"],
            "fetch_errors": [],
            "total_repos": 2,
            "total_cross_refs": 2,
        }

    def test_contains_summary(self):
        output = format_text(self.result)
        self.assertIn("Total repos: 2", output)
        self.assertIn("Total cross-references: 2", output)

    def test_orphans_section(self):
        output = format_text(self.result)
        self.assertIn("ORPHAN REPOS", output)
        self.assertIn("c/d", output)

    def test_matrix_section(self):
        output = format_text(self.result)
        self.assertIn("REFERENCE MATRIX", output)
        self.assertIn("a/b", output)


class TestFormatMarkdown(unittest.TestCase):
    """Test markdown formatting."""

    def setUp(self):
        self.result = {
            "matrix": {
                "a/b": {"outbound_count": 2, "inbound_count": 1},
                "c/d": {"outbound_count": 0, "inbound_count": 0},
            },
            "orphans": ["c/d"],
            "islands": ["c/d"],
            "fetch_errors": [],
            "total_repos": 2,
            "total_cross_refs": 2,
        }

    def test_contains_table(self):
        output = format_markdown(self.result)
        self.assertIn("| Repo |", output)
        self.assertIn("| a/b |", output)
        self.assertIn("| c/d |", output)

    def test_orphan_status(self):
        output = format_markdown(self.result)
        self.assertIn("orphan", output)


if __name__ == "__main__":
    unittest.main()
