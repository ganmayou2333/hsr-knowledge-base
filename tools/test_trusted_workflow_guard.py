"""Exercise the actual workflow's pre-checkout base guard with a local repo."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
import unittest


class TrustedWorkflowGuardTests(unittest.TestCase):
    def test_base_guard_rejects_wrong_event_ref_sha_and_checkout(self):
        bash = shutil.which('bash')
        if not bash and os.name == 'nt':
            git = shutil.which('git')
            candidate = Path(git).resolve().parent.parent / 'usr' / 'bin' / 'bash.exe' if git else None
            if candidate and candidate.is_file():
                bash = str(candidate)
        if not bash:
            self.skipTest('bash is unavailable')
        workflow = (Path(__file__).resolve().parent.parent / '.github/workflows/wiki-trusted-data.yml').read_text(encoding='utf-8')
        marker = '      - name: Confirm trusted workflow and checkout base\n'
        self.assertEqual(workflow.count(marker), 1)
        block = workflow.split(marker, 1)[1].split('      - name:', 1)[0]
        self.assertIn('EXPECTED_BASE: ${{ github.event.pull_request.base.sha }}', block)
        self.assertIn('        run: |\n', block)
        script = textwrap.dedent(block.split('        run: |\n', 1)[1])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(['git', 'init', '-q', str(root / 'trusted')], check=True)
            subprocess.run(['git', '-C', str(root / 'trusted'), '-c', 'user.name=Test', '-c',
                            'user.email=test@example.invalid', 'commit', '--allow-empty', '-qm', 'fixture'], check=True)
            sha = subprocess.check_output(['git', '-C', str(root / 'trusted'), 'rev-parse', 'HEAD'], text=True).strip()
            env = dict(os.environ, GITHUB_EVENT_NAME='pull_request_target', GITHUB_REF='refs/heads/main',
                       GITHUB_SHA=sha, GITHUB_WORKFLOW_SHA=sha, EXPECTED_BASE=sha)
            def execute(changes):
                return subprocess.run([bash, '-e', '-c', script], cwd=root, env=env | changes,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode
            self.assertEqual(execute({}), 0)
            for change in ({'GITHUB_EVENT_NAME': 'pull_request'}, {'GITHUB_REF': 'refs/heads/other'},
                           {'GITHUB_SHA': '0' * 40}, {'EXPECTED_BASE': '0' * 40},
                           {'GITHUB_WORKFLOW_SHA': '0' * 40},
                           {'GITHUB_SHA': '0' * 40, 'EXPECTED_BASE': '0' * 40}):
                with self.subTest(change=change):
                    self.assertNotEqual(execute(change), 0)


    def test_live_main_guards_reject_moved_base_and_api_failure(self):
        bash = shutil.which('bash')
        if not bash and os.name == 'nt':
            git = shutil.which('git')
            candidate = Path(git).resolve().parent.parent / 'usr' / 'bin' / 'bash.exe' if git else None
            if candidate and candidate.is_file():
                bash = str(candidate)
        if not bash:
            self.skipTest('bash is unavailable')
        workflow = (Path(__file__).resolve().parent.parent / '.github/workflows/wiki-trusted-data.yml').read_text(encoding='utf-8')
        for phase in ('before', 'after'):
            marker = f'      - name: Check live main {phase} inspection\n'
            self.assertEqual(workflow.count(marker), 1)
            block = workflow.split(marker, 1)[1].split('      - name:', 1)[0]
            script = textwrap.dedent(block.split('        run: |\n', 1)[1].split('      #', 1)[0])
            # Stub only the network command; execute the exact workflow shell.
            stub = 'gh() { test "$1" = api && test "$2" = repos/owner/repo/branches/main || return 1; [ "$FAIL_API" = 1 ] && return 1; printf "%s" "$LIVE_SHA"; }\n'
            env = dict(os.environ, GITHUB_REPOSITORY='owner/repo', EXPECTED_BASE='a' * 40, LIVE_SHA='a' * 40, FAIL_API='0')
            def execute(changes):
                return subprocess.run([bash, '-e', '-c', stub + script], env=env | changes,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode
            with self.subTest(phase=phase):
                self.assertEqual(execute({}), 0)
                self.assertNotEqual(execute({'LIVE_SHA': 'b' * 40}), 0)
                self.assertNotEqual(execute({'LIVE_SHA': ''}), 0)
                self.assertNotEqual(execute({'FAIL_API': '1'}), 0)

    def test_workflow_trust_boundary_policy(self):
        """Static policy for the trusted workflow: triggers, permissions, PR checkout and ordering.

        This does not prove GitHub's runtime behaviour. It stops accidental drift
        that would give fork code a privileged context, run PR files, or publish
        artifacts before every check has passed.
        """
        import re
        workflow = (Path(__file__).resolve().parent.parent / '.github/workflows/wiki-trusted-data.yml').read_text(encoding='utf-8')
        code_lines = [line for line in workflow.splitlines() if not line.lstrip().startswith('#')]
        header = workflow.split('\njobs:', 1)[0]
        # Only pull_request_target on main may trigger this workflow.
        self.assertEqual(re.findall(r'^  ([a-z_]+):$', header, re.M), ['pull_request_target'])
        self.assertIn('branches: [main]', header)
        # The top-level token is read-only; no write scopes, OIDC tokens, or repository secrets.
        permissions = re.search(r'^permissions:\n((?:  .+\n)+)', workflow, re.M)
        self.assertIsNotNone(permissions)
        self.assertEqual(permissions.group(1), '  contents: read\n  pull-requests: read\n')
        self.assertNotIn(': write', workflow)
        self.assertNotIn('id-token', workflow)
        self.assertNotIn('secrets.', workflow)
        # Only the two reviewed actions are used, and checkouts keep no credentials.
        self.assertEqual(set(re.findall(r'uses:\s*(\S+)', workflow)),
                         {'actions/checkout@v7', 'actions/upload-artifact@v7'})
        self.assertEqual(workflow.count('uses: actions/checkout@v7'), workflow.count('persist-credentials: false'))
        # PR content is checked out only as data under input/ and is never executed.
        self.assertEqual(workflow.count('allow-unsafe-pr-checkout: true'), 1)
        self.assertIn('ref: refs/pull/${{ github.event.pull_request.number }}/head', workflow)
        allowed_input_uses = ('path: input', 'git -C input rev-parse HEAD', '"$GITHUB_WORKSPACE/input"')
        for line in code_lines:
            if re.search(r'\binput\b', line):
                self.assertTrue(any(marker in line for marker in allowed_input_uses), line)
        for line in code_lines:
            self.assertNotRegex(line, r'\b(pip|pip3|npm|npx|yarn|make|bash|node|docker)\b')
            if re.search(r'\bpython3?\b', line):
                self.assertIn(' -I ', line)
                self.assertIn('$GITHUB_WORKSPACE/trusted/tools/', line)
        # Failures must stop before any receipt or preview is uploaded.
        self.assertNotIn('always()', workflow)
        self.assertNotIn('continue-on-error', workflow)
        order = [workflow.index(marker) for marker in (
            'Verify PR remains current before inspection',
            'Inspect untrusted data using trusted tools',
            'Build isolated preview with trusted code',
            'Verify PR remains current after inspection',
            'Check live main after inspection',
            'Record trusted check context',
            'Upload trusted check context',
            'Upload unpublished trusted-build preview',
        )]
        self.assertEqual(order, sorted(order))


if __name__ == '__main__':
    unittest.main()
