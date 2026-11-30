import unittest
from types import SimpleNamespace
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from spotai.refactor_preview import replacement_preview
from spotai.reporter import ReportExporter
from spotai.models import AnalysisReport, CodeIssue
import tempfile


class TestRefactorPreview(unittest.TestCase):
    def issue(self, **changes):
        fields = dict(start_line=2, end_line=3, code_snippet="def value():\n    return 1",
                      ai_refactored_code="def value():\n    return 2")
        return SimpleNamespace(**(fields | changes))

    def test_replaces_only_exact_range_and_preserves_crlf(self):
        source = "# header\r\ndef value():\r\n    return 1\r\n# footer\r\n"
        issue = self.issue(code_snippet="def value():\r\n    return 1")
        self.assertEqual(replacement_preview(source, issue, "code.py"), source.replace("return 1", "return 2"))

    def test_preserves_nested_indentation(self):
        source = "class Example:\n    def value(self):\n        return 1\n"
        issue = self.issue(code_snippet="    def value(self):\n        return 1",
                           ai_refactored_code="def value(self):\n    return 2")
        self.assertEqual(replacement_preview(source, issue, "code.py"), source.replace("return 1", "return 2"))

    def test_rejects_mismatched_source_and_invalid_python(self):
        source = "# header\ndef value():\n    return 1\n"
        self.assertIsNone(replacement_preview(source, self.issue(code_snippet="other"), "code.py"))
        self.assertIsNone(replacement_preview(source, self.issue(ai_refactored_code="def ("), "code.py"))

    def test_illustrative_offline_suggestions_are_copy_only(self):
        source = "# header\ndef value():\n    return 1\n"
        self.assertIsNone(replacement_preview(source, self.issue(ai_provider="Offline heuristic (illustrative suggestion)"), "code.py"))

    def test_snippet_api_attaches_complete_file_for_live_suggestion(self):
        from spotai.web_server import analyze_snippet, AnalyzeSnippetRequest, snippet_analyzer
        source = "# header\ndef value():\n    return 1\n# footer\n"
        issue = vars(self.issue(ai_provider="Groq Cloud LLM"))
        with patch.object(snippet_analyzer, "analyze_snippet", return_value={"status": "success", "issues": [issue]}):
            result = analyze_snippet(AnalyzeSnippetRequest(code=source, language="python"))
        self.assertEqual(result["issues"][0]["refactored_file"], source.replace("return 1", "return 2"))

    def test_export_escapes_suggestions_and_embeds_controls(self):
        issue = CodeIssue("1", "AST", "SMELL", "Test", "MEDIUM", "code.py", 1, 1, "x", "message",
                          ai_refactored_code="</textarea><script>alert(1)</script>")
        report = AnalysisReport("demo", "4", 1, 1, 1, 1, 90, True, issues=[issue])
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "dashboard.html"
            ReportExporter.save_html_dashboard(report, str(target))
            content = target.read_text(encoding="utf-8")
        self.assertIn("data-review-copy", content)
        self.assertIn("data-review-theme", content)
        self.assertIn("white-space:nowrap", content)
        self.assertNotIn("</textarea><script>alert(1)</script>", content)


if __name__ == "__main__":
    unittest.main()
