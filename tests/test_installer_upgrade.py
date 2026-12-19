"""GAICA local upgrade safety; no model, network or Git history required."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
import installer_upgrade as upgrades


class InstallerUpgradeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / upgrades.MANIFEST
        self.core = self.root / '.claude/engineering'

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(KIT/'install.py'), '--target', str(self.root), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_manifest_records_the_source_commit_when_known_and_says_unknown_otherwise(self):
        import os
        env = {**os.environ, 'GAICA_SOURCE_COMMIT': '0123456789abcdef0123456789abcdef01234567'}
        subprocess.run([sys.executable, str(KIT/'install.py'), '--target', str(self.root),
                        '--harness', 'claude', '--enable-hooks'], check=True, capture_output=True, env=env)
        self.assertEqual(json.loads(self.manifest.read_text())['source_commit'],
                         '0123456789abcdef0123456789abcdef01234567')
        self.assertEqual(upgrades.source_commit(Path('/nonexistent-gaica-source'), {}), 'unknown')

    def test_upgrade_preserves_project_owned_data_and_refreshes_managed_code(self):
        self.cli('--harness','claude','--enable-hooks')
        policy = self.core/'policy.json'
        decision = self.core/'decision.json'
        policy.write_text('{"owned_by":"human"}')
        decision.write_text('{"status":"approved","approved_by":"human"}')
        with (self.root/'CLAUDE.md').open('a') as f: f.write('\nHuman custom instructions.\n')
        runtime = self.core/'workflow.py'
        old = b'# earlier managed version\n'
        runtime.write_bytes(old)
        manifest = json.loads(self.manifest.read_text())
        manifest['version'] = '0.8.0'
        manifest['files']['.claude/engineering/workflow.py'] = hashlib.sha256(old).hexdigest()
        self.manifest.write_text(json.dumps(manifest))
        self.assertIn('0.8.0 -> 0.8.1',self.cli('--dry-run'))
        self.assertEqual(runtime.read_bytes(),old)
        result = self.cli()
        self.assertIn('Backup:',result)
        self.assertEqual(runtime.read_bytes(),(KIT/'.claude/engineering/workflow.py').read_bytes())
        self.assertEqual(policy.read_text(),'{"owned_by":"human"}')
        self.assertEqual(decision.read_text(),'{"status":"approved","approved_by":"human"}')
        self.assertIn('Human custom instructions.', (self.root/'CLAUDE.md').read_text())
        self.assertEqual(json.loads(self.manifest.read_text())['version'],'0.8.1')
        backups = list((self.root/'.hms-state/installer/backups').glob('*/.claude/engineering/workflow.py'))
        self.assertEqual([p.read_bytes() for p in backups],[old])

    def test_legacy_instruction_migration_and_no_duplicate_markers(self):
        self.cli()
        self.manifest.unlink()
        legacy = json.loads((KIT/'installer-legacy.json').read_text())['instruction_templates'][0]
        guide = self.root/'CLAUDE.md'
        guide.write_text('Human prefix\n<!-- good-ai-coding-architecture -->\n'+legacy+'\nHuman suffix\n')
        self.assertIn('legacy (no version manifest)', self.cli())
        content = guide.read_text()
        self.assertIn('Human prefix',content)
        self.assertIn('Human suffix',content)
        self.assertIn('AskUserQuestion',content)
        self.assertEqual(content.count('<!-- good-ai-coding-architecture -->'),1)
        self.cli()
        self.assertEqual(guide.read_text(),content)

    def test_unknown_local_modification_and_newer_version_refused(self):
        self.cli()
        runtime = self.core/'workflow.py'
        runtime.write_text('# locally changed\n')
        before = self.manifest.read_bytes()
        self.assertIn('Locally modified',self.cli(ok=False))
        self.assertEqual(runtime.read_text(),'# locally changed\n')
        self.assertEqual(self.manifest.read_bytes(),before)
        data=json.loads(before);data['version']='99.0.0';self.manifest.write_text(json.dumps(data))
        self.assertIn('downgrade',self.cli(ok=False))

    def test_active_workflow_refuses_upgrade(self):
        self.cli()
        state=self.core/'workflow/state.json';state.parent.mkdir();state.write_text('{"phase":"APPROVAL"}')
        guide=self.root/'CLAUDE.md'; data=guide.read_text()
        self.assertIn('Active GAICA workflow',self.cli('--harness','codex',ok=False))
        self.assertEqual(guide.read_text(),data)
        self.assertFalse((self.root/'AGENTS.md').exists())
        self.assertEqual(state.read_text(),'{"phase":"APPROVAL"}')

    def test_rollback_restores_replaced_files_if_reindex_fails(self):
        a=self.root/'a';a.write_bytes(b'old')
        b=self.root/'new'
        def fail():raise RuntimeError('index failure')
        with self.assertRaises(RuntimeError):upgrades.apply(self.root,{a:b'new',b:b'x'},fail)
        self.assertEqual(a.read_bytes(),b'old');self.assertFalse(b.exists())

    def test_preserves_installed_custom_profile_on_implicit_reinstall(self):
        self.cli('--harness','generic','--skills-path','custom/skills','--instructions-path','CUSTOM.md')
        self.cli()
        self.assertTrue((self.root/'CUSTOM.md').exists())
        self.assertFalse((self.root/'CLAUDE.md').exists())
        self.assertFalse((self.root/'AGENTS.md').exists())

if __name__ == '__main__':unittest.main()
