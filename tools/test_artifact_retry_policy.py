"""Tests for the pure preview artifact download retry policy and its CLI."""
import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

from tools.artifact_retry_policy import (
    BACKOFF_SECONDS,
    CATEGORY_DIGEST_MISMATCH,
    CATEGORY_ID_NOT_FOUND,
    CATEGORY_NAME_NOT_FOUND,
    CATEGORY_PERMISSION_OR_404,
    CATEGORY_SUCCESS,
    CATEGORY_UNKNOWN,
    MAX_ATTEMPTS,
    classify_failure,
    decide,
    main,
)

SUCCESS_TEXTS = (None, "", "success", "succeeded")


class DecideTests(unittest.TestCase):
    def test_success_needs_no_retry(self):
        for text in SUCCESS_TEXTS:
            with self.subTest(text=text):
                decision = decide(1, text)
                self.assertEqual(decision.category, CATEGORY_SUCCESS)
                self.assertFalse(decision.retry)
                self.assertEqual(decision.wait_seconds, 0)
                self.assertEqual(decision.action, "success")
                self.assertIn("succeeded", decision.reason)

    def test_name_not_found_retries_with_5_then_10_seconds(self):
        text = (
            "Unable to find any artifacts for the associated workflow: "
            "no artifact named wiki-preview-37-abc is listed for run 123 (attempt 1)"
        )
        first = decide(1, text)
        self.assertEqual(first.category, CATEGORY_NAME_NOT_FOUND)
        self.assertTrue(first.retry)
        self.assertEqual(first.wait_seconds, BACKOFF_SECONDS[0])
        self.assertEqual(first.action, "retry")
        self.assertEqual(first.attempts_remaining, MAX_ATTEMPTS - 1)

        second = decide(2, text)
        self.assertTrue(second.retry)
        self.assertEqual(second.wait_seconds, BACKOFF_SECONDS[1])

    def test_id_not_found_is_transient(self):
        for text in (
            "No artifacts found",
            "No artifacts found for artifact ID 14651138977",
            "No artifact was found with the provided ID",
        ):
            with self.subTest(text=text):
                decision = decide(1, text)
                self.assertEqual(decision.category, CATEGORY_ID_NOT_FOUND)
                self.assertTrue(decision.retry)
                self.assertEqual(decision.wait_seconds, 5)

    def test_permission_and_http_404_fail_immediately(self):
        for text in (
            "Resource not accessible by integration",
            "gh: HTTP 403: Resource not accessible by integration",
            "HTTP 401: Bad credentials",
            "Permission denied while listing artifact wiki-preview-37-abc for run 123: Forbidden",
            "Artifact listing returned HTTP 404 for run 123 artifact wiki-preview-37-abc: Not Found",
        ):
            with self.subTest(text=text):
                decision = decide(1, text)
                self.assertEqual(decision.category, CATEGORY_PERMISSION_OR_404)
                self.assertFalse(decision.retry)
                self.assertEqual(decision.wait_seconds, 0)
                self.assertEqual(decision.action, "fail")
                self.assertIn("not retrying", decision.reason)

    def test_digest_mismatch_fails_immediately(self):
        for text in (
            "Digest mismatch on attempt 1: uploaded abc123, downloaded def456",
            "download-artifact: digest-mismatch: error",
            "The downloaded archive checksum mismatch was detected",
            "Digest validation failed for artifact(s): wiki-preview-37-abc. Use 'digest-mismatch: warn' to continue on mismatch.",
        ):
            with self.subTest(text=text):
                decision = decide(2, text)
                self.assertEqual(decision.category, CATEGORY_DIGEST_MISMATCH)
                self.assertFalse(decision.retry)
                self.assertEqual(decision.wait_seconds, 0)
                self.assertEqual(decision.action, "fail")

    def test_attempt_budget_is_exhausted_after_three(self):
        text = "Download attempt 3 failed without a classified cause"
        third = decide(MAX_ATTEMPTS, text)
        self.assertEqual(third.category, CATEGORY_UNKNOWN)
        self.assertFalse(third.retry)
        self.assertEqual(third.wait_seconds, 0)
        self.assertEqual(third.action, "fail")
        self.assertIn("budget is exhausted", third.reason)
        self.assertEqual(third.attempts_remaining, 0)

        beyond = decide(MAX_ATTEMPTS + 1, text)
        self.assertFalse(beyond.retry)
        self.assertEqual(beyond.wait_seconds, 0)

    def test_waited_seconds_prevents_double_waiting(self):
        text = "Unable to find any artifacts for the associated workflow"
        partial = decide(2, text, waited_seconds=4)
        self.assertTrue(partial.retry)
        self.assertEqual(partial.wait_seconds, BACKOFF_SECONDS[1] - 4)
        already_waited = decide(2, text, waited_seconds=BACKOFF_SECONDS[1])
        self.assertTrue(already_waited.retry)
        self.assertEqual(already_waited.wait_seconds, 0)

    def test_unknown_failure_is_retried_but_bounded(self):
        decision = decide(1, "something unexpected happened while extracting")
        self.assertEqual(decision.category, CATEGORY_UNKNOWN)
        self.assertTrue(decision.retry)
        self.assertEqual(decision.wait_seconds, 5)
        self.assertFalse(decide(3, "something unexpected happened while extracting").retry)

    def test_invalid_arguments_are_rejected(self):
        for attempt in (0, -1):
            with self.subTest(attempt=attempt):
                with self.assertRaises(ValueError):
                    decide(attempt, "No artifacts found")
        with self.assertRaises(TypeError):
            decide(1, "No artifacts found", waited_seconds=1.5)
        with self.assertRaises(ValueError):
            decide(1, "No artifacts found", waited_seconds=-1)

    def test_workflow_canonical_texts_classify_as_intended(self):
        cases = {
            "Download attempt 1 reported failure although the downloaded file exists and matches the recorded upload SHA-256; treating as transient": (
                CATEGORY_UNKNOWN,
                True,
            ),
            "Artifact named wiki-preview-37-abc is listed for run 123, but the download failed before an extracted file could be verified; treating the download transport error as transient (attempt 1)": (
                CATEGORY_UNKNOWN,
                True,
            ),
            "Unable to download artifact(s): Artifact not found for name: wiki-preview-37-abc": (
                CATEGORY_NAME_NOT_FOUND,
                True,
            ),
            "No artifacts found for ID: 14651138977": (
                CATEGORY_ID_NOT_FOUND,
                True,
            ),
            "Permission denied while listing artifact wiki-preview-37-abc for run 123: HTTP 403": (
                CATEGORY_PERMISSION_OR_404,
                False,
            ),
            "Artifact listing returned HTTP 404 for run 123 artifact wiki-preview-37-abc: Not Found": (
                CATEGORY_PERMISSION_OR_404,
                False,
            ),
            "Digest mismatch on attempt 1: uploaded abc, downloaded def": (
                CATEGORY_DIGEST_MISMATCH,
                False,
            ),
        }
        for text, (category, retry) in cases.items():
            with self.subTest(text=text):
                self.assertEqual(classify_failure(text), category)
                self.assertEqual(decide(1, text).retry, retry)


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            return main(argv), stdout.getvalue()

    def test_retry_exit_code_outputs_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            failure = root / "failure.txt"
            failure.write_text("Unable to find any artifacts for the associated workflow", encoding="utf-8")
            output = root / "github-output.txt"
            summary = root / "summary.md"
            code, stdout = self.run_cli(
                [
                    "--attempt",
                    "1",
                    "--failure-file",
                    str(failure),
                    "--github-output",
                    str(output),
                    "--summary-file",
                    str(summary),
                ]
            )
            self.assertEqual(code, 0, stdout)
            self.assertIn("::warning::", stdout)
            lines = output.read_text(encoding="utf-8").splitlines()
            self.assertIn("retry=true", lines)
            self.assertIn("wait_seconds=5", lines)
            self.assertIn(f"category={CATEGORY_NAME_NOT_FOUND}", lines)
            bullet = summary.read_text(encoding="utf-8")
            self.assertIn("Attempt 1: failed (name-not-found); waiting 5s", bullet)
            self.assertIn("category=name-not-found", output.read_text(encoding="utf-8"))

    def test_non_retryable_failure_exits_nonzero_unless_diagnose_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            failure = root / "failure.txt"
            failure.write_text("Digest mismatch: uploaded abc, downloaded def", encoding="utf-8")
            args = ["--attempt", "1", "--failure-file", str(failure)]
            code, stdout = self.run_cli(args)
            self.assertEqual(code, 1)
            self.assertIn("::error::", stdout)

            code, stdout = self.run_cli(args + ["--diagnose-only"])
            self.assertEqual(code, 0)
            self.assertIn("::error::", stdout)

    def test_exhausted_attempts_exit_nonzero(self):
        code, _ = self.run_cli(["--attempt", str(MAX_ATTEMPTS), "--failure-text", "no artifacts found"])
        self.assertEqual(code, 1)

    def test_success_exits_zero_and_reports_no_retry(self):
        code, stdout = self.run_cli(["--attempt", "1", "--failure-text", "success"])
        self.assertEqual(code, 0)
        self.assertIn("no retry needed", stdout)

    def test_missing_failure_file_and_bad_attempt_report_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist.txt"
            code, stdout = self.run_cli(["--attempt", "1", "--failure-file", str(missing)])
            self.assertEqual(code, 2)
            self.assertIn("::error::", stdout)
        code, stdout = self.run_cli(["--attempt", "0", "--failure-text", "No artifacts found"])
        self.assertEqual(code, 2)
        self.assertIn("::error::", stdout)


WORKFLOW_PATH = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "wiki-quality.yml"
ATTEMPT_1 = "Download preview input for round-trip verification (attempt 1)"
ATTEMPT_2 = "Download preview input for round-trip verification (attempt 2)"
ATTEMPT_3 = "Final preview download (attempt 3, failure fails the job)"
DECIDE_1 = "Decide retry after preview download attempt 1"
DECIDE_2 = "Decide retry after preview download attempt 2"
DIAGNOSE_3 = "Diagnose final preview download failure"


def _step_blocks(text):
    """Map each job step's ``name:`` to its raw text, without a YAML dependency.

    Step items in wiki-quality.yml start with exactly six spaces and a dash, so a
    line-based split is enough for these structural checks. CI does not install PyYAML.
    """
    blocks = {}
    key = None
    for line in text.splitlines():
        if line.startswith("      - "):
            head = line[len("      - "):]
            key = head[len("name: "):] if head.startswith("name: ") else head
            blocks[key] = [line]
        elif key is not None:
            blocks[key].append(line)
    return {name: "\n".join(lines) for name, lines in blocks.items()}


class WorkflowWiringTests(unittest.TestCase):
    """Pin the download/retry invariants of wiki-quality.yml (text checks, no network)."""

    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW_PATH.read_text(encoding="utf-8")
        cls.blocks = _step_blocks(cls.text)

    def block(self, name):
        self.assertIn(name, self.blocks, f"workflow step missing: {name}")
        return self.blocks[name]

    def test_only_first_two_downloads_may_fail_and_final_download_fails_job(self):
        self.assertIn("continue-on-error: true", self.block(ATTEMPT_1))
        self.assertIn("continue-on-error: true", self.block(ATTEMPT_2))
        self.assertNotIn("continue-on-error", self.block(ATTEMPT_3))

    def test_every_download_enables_digest_mismatch_error(self):
        for name in (ATTEMPT_1, ATTEMPT_2, ATTEMPT_3):
            with self.subTest(step=name):
                self.assertIn("digest-mismatch: error", self.block(name))

    def test_retry_decisions_and_diagnosis_are_never_swallowed(self):
        for name in (DECIDE_1, DECIDE_2, DIAGNOSE_3):
            with self.subTest(step=name):
                self.assertNotIn("continue-on-error", self.block(name))

    def test_only_final_diagnosis_uses_diagnose_only(self):
        self.assertIn("--diagnose-only", self.block(DIAGNOSE_3))
        for name in (DECIDE_1, DECIDE_2):
            with self.subTest(step=name):
                self.assertNotIn("--diagnose-only", self.block(name))

    def test_waits_come_from_policy_outputs_not_hard_coded_sleeps(self):
        self.assertIn(
            "WAIT_SECONDS: ${{ steps.decide_preview_attempt_1.outputs.wait_seconds }}",
            self.block("Wait before preview download attempt 2"),
        )
        self.assertIn(
            "WAIT_SECONDS: ${{ steps.decide_preview_attempt_2.outputs.wait_seconds }}",
            self.block("Wait before final preview download attempt 3"),
        )
        self.assertIsNone(re.search(r"sleep\s+(5|10)\b", self.text))

    def test_byte_comparison_and_package_verification_gate_success(self):
        verify = self.block("Verify downloaded preview input")
        self.assertIn(
            'cmp "$RUNNER_TEMP/wiki-preview.zip" "$RUNNER_TEMP/preview-roundtrip/wiki-preview.zip"',
            verify,
        )
        self.assertIn("extract_preview_zip", verify)
        for name in ("download_preview_attempt_1", "download_preview_attempt_2", "download_preview_attempt_3"):
            with self.subTest(step=name):
                self.assertIn(f"steps.{name}.outcome == 'success'", verify)

    def test_recovered_download_is_reported_as_warning_not_success(self):
        summary = self.block("Summarize preview download")
        self.assertIn("::warning::Preview download succeeded only after a retry", summary)
        self.assertIn("::notice::Preview download succeeded on the first attempt.", summary)

    def test_probe_listing_has_read_only_actions_permission(self):
        self.assertRegex(self.text, r"(?m)^  actions: read$")


if __name__ == "__main__":
    unittest.main()
