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
        self.assertEqual((path/'.commit').read_text().strip(),self.commit)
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

if __name__=='__main__':unittest.main()
