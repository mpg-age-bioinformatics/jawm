"""Exercise exported ref stamps using a local Git repository, never a remote service."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from jawm.cli import _resolve_git_to_local

class SourceProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.repo=self.root/'repo';self.repo.mkdir()
        self.git('init','-b','main');self.git('config','user.email','test@example.org');self.git('config','user.name','Test')
        (self.repo/'rnaseq.py').write_text('# workflow fixture\n')
        self.git('add','.');self.git('commit','-m','fixture')
        self.commit=self.git('rev-parse','HEAD')
        # Two tags on one commit: requested tag cannot be recovered from the SHA alone.
        self.git('tag','-a','v1.0.0','-m','first',date='2030-01-01T00:00:00Z')
        self.git('tag','-a','v2.0.0','-m','second',date='2029-01-01T00:00:00Z')
        self.git('tag','v0.5.0')
    def git(self,*args,date=None):
        env=os.environ.copy()
        if date:env['GIT_COMMITTER_DATE']=date
        return subprocess.run(['git',*args],cwd=self.repo,env=env,check=True,capture_output=True,text=True).stdout.strip()
    def resolve(self,ref):
        with patch('jawm.cli._normalize_git_url',return_value=(self.repo.as_uri(),ref,'')):
            path=Path(_resolve_git_to_local('fixture',self.root/'cache'))
        data=json.loads((path/'.jawm-source.json').read_text())
        self.assertFalse((path/'.commit').exists())
        self.assertEqual(data['commit'],self.commit)
        return path,data
    def test_explicit_annotated_and_lightweight_tags_and_cache_hits(self):
        for tag in ['v1.0.0','v2.0.0','v0.5.0']:
            path,data=self.resolve(tag)
            self.assertEqual((data['ref_type'],data['resolved_ref'],data['requested_ref']),('tag',tag,tag))
            (path/'.jawm-source.json').unlink()
            _,again=self.resolve(tag);self.assertEqual(again,data)
    def test_special_selectors_keep_the_concrete_tag_and_original_selector(self):
        for selector,expected in [('last-tag','v1.0.0'),('latest-tag','v2.0.0')]:
            _,data=self.resolve(selector)
            self.assertEqual(data['resolved_ref'],expected);self.assertEqual(data['requested_ref'],selector)
            self.assertEqual(data['ref_type'],'tag')
    def test_tag_selectors_stay_tags_when_a_branch_has_the_same_name(self):
        self.git('branch','v1.0.0')
        with self.assertRaises(RuntimeError):self.resolve('v1.0.0')
        for ref in ['last-tag','refs/tags/v1.0.0']:
            _,data=self.resolve(ref)
            self.assertEqual(data['ref_type'],'tag');self.assertEqual(data['resolved_ref'],'v1.0.0')

    def test_branch_and_commit_do_not_claim_a_tag(self):
        for ref,kind in [('main','branch'),(self.commit,'commit'),(None,'default')]:
            _,data=self.resolve(ref);self.assertEqual(data['ref_type'],kind)

    def test_default_cache_reuse_and_old_or_malformed_stamp_refresh(self):
        path, data = self.resolve(None)
        self.assertEqual(self.resolve(None), (path, data))
        stamp = path / '.jawm-source.json'
        for invalid in [None, '{broken', '{}', '[]', '{"commit": "short"}']:
            with self.subTest(stamp=invalid):
                if invalid is None:
                    stamp.unlink()
                else:
                    stamp.write_text(invalid)
                # Older cache entries must be refreshed without reading this file.
                (path / '.commit').write_text('obsolete and invalid')
                self.assertEqual(self.resolve(None), (path, data))

    def test_nested_exports_find_the_root_stamp(self):
        from jawm.cli import _find_source_stamp, _read_source_commit
        nested = self.repo / 'examples' / 'nested'
        nested.mkdir(parents=True)
        (nested / 'demo.py').write_text('# nested workflow\n')
        self.git('add', '.')
        self.git('commit', '-m', 'nested workflow')
        commit = self.git('rev-parse', 'HEAD')
        for subpath in ['examples/nested', 'examples/nested/demo.py']:
            with patch('jawm.cli._normalize_git_url', return_value=(self.repo.as_uri(), 'main', subpath)):
                target = _resolve_git_to_local('fixture', self.root / 'cache')
            self.assertEqual(_read_source_commit(_find_source_stamp(target)), commit)

    def run_cli(self, target='https://example.org/tests/repo.git@v1.0.0'):
        # Translate only the Git transport URL; exercise the actual CLI staging,
        # folder reuse and logging paths with an isolated local remote.
        repo_root = Path(__file__).resolve().parents[1]
        env = {k: v for k, v in os.environ.items() if not k.startswith('JAWM_')}
        env.update({'PYTHONPATH': str(repo_root), 'PYTHONDONTWRITEBYTECODE': '1',
                    'JAWM_CONFIG_FILE': '/dev/null',
                    'JAWM_MONITORING_DIRECTORY': str(self.root / 'monitoring')})
        script = (
            'import sys; import jawm.cli as cli; original = cli._git; local_url = sys.argv[1]\n'
            'def local_git(*args, **kwargs):\n'
            '    args = tuple(local_url if arg == "https://example.org/tests/repo.git" else arg for arg in args)\n'
            '    return original(*args, **kwargs)\n'
            'cli._git = local_git\n'
            'sys.argv = ["jawm", *sys.argv[2:]]\n'
            'cli.main()\n'
        )
        work_dir = self.root / 'run'
        work_dir.mkdir(exist_ok=True)
        return subprocess.run(
            [sys.executable, '-c', script, self.repo.as_uri(), target,
             '--git-cache', str(self.root / 'cache'),
             '--logs-directory', str(self.root / 'logs')],
            cwd=work_dir, env=env, capture_output=True, text=True, timeout=30)

    def test_cli_exports_and_reuses_json_only_and_preserves_selected_tag(self):
        for tag in ['v1.0.0', 'v2.0.0', 'last-tag', 'latest-tag']:
            result = self.run_cli('https://example.org/tests/repo.git@' + tag)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            stamp = self.root / 'run' / 'repo' / '.jawm-source.json'
            data = json.loads(stamp.read_text())
            self.assertEqual(data['commit'], self.commit)
            self.assertEqual(data['requested_ref'], tag)
            self.assertFalse((stamp.parent / '.commit').exists())
            self.assertIn('Found git stamp commit: ' + self.commit[:8], result.stdout)

    def test_cli_rejects_mismatched_missing_and_malformed_json_commit(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        stamp = self.root / 'run' / 'repo' / '.jawm-source.json'
        data = json.loads(stamp.read_text())
        for value in ['0' * 40, 'short', None]:
            with self.subTest(commit=value):
                data['commit'] = value
                stamp.write_text(json.dumps(data))
                result = self.run_cli()
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                message = 'but requested tag/ref' if value == '0' * 40 else 'missing or invalid .jawm-source.json'
                self.assertIn(message, result.stdout)
        stamp.unlink()
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('missing or invalid .jawm-source.json', result.stdout)

    def test_local_nested_workflow_modification_warning_uses_json_stamp(self):
        workflow = self.root / 'staged' / 'nested' / 'workflow.py'
        workflow.parent.mkdir(parents=True)
        workflow.write_text('# local workflow\n')
        stamp = workflow.parent.parent / '.jawm-source.json'
        stamp.write_text(json.dumps({'commit': self.commit}))
        stamp_time = stamp.stat().st_mtime
        os.utime(workflow, (stamp_time + 10, stamp_time + 10))
        result = self.run_cli(str(workflow))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Found git stamp commit: ' + self.commit[:8], result.stdout)
        self.assertIn('Local directory modified since export of commit ' + self.commit[:8], result.stdout)

if __name__=='__main__':unittest.main()
