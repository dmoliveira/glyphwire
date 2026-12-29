import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from glyphwire.cli import main
from glyphwire.install import CHOICES, MARKER, manage


class InstallationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_aliases_and_paths(self):
        for target in CHOICES:
            plan = manage("install", [target], self.root, dry_run=True)
            self.assertEqual(len(plan), 3 if target == "all" else 1)
            self.assertTrue(
                all(p.is_relative_to(self.root) and s == "would install" for p, s in plan)
            )
        self.assertEqual(list(self.root.iterdir()), [])
        plan = manage(
            "install",
            ["codex", "codex-app", "muse", "dsh", "cursor", "antigravity", "copilot"],
            self.root,
        )
        self.assertEqual(plan, [(self.root / ".agents/skills/glyphwire", "installed")])
        self.assertIn(
            "allow_implicit_invocation: false", (plan[0][0] / "agents/openai.yaml").read_text()
        )
        self.assertEqual(plan, manage("install", ["shared"], self.root))
        self.assertEqual(plan, manage("doctor", ["codex"], self.root))

    def test_uninstall_only_ours(self):
        plans = manage("install", ["all"], self.root)
        for folder, _ in plans:
            self.assertTrue((folder / MARKER).exists())
            text = (folder / "SKILL.md").read_text()
            self.assertIn("name: glyphwire", text)
            self.assertEqual("disable-model-invocation: true" in text, ".claude" in folder.parts)
        note = plans[0][0] / "notes.txt"
        note.write_text("local addition")
        self.assertEqual(
            {s for _, s in manage("uninstall", ["all"], self.root, dry_run=True)}, {"would remove"}
        )
        self.assertEqual({s for _, s in manage("uninstall", ["all"], self.root)}, {"removed"})
        self.assertEqual(note.read_text(), "local addition")
        self.assertFalse(plans[1][0].exists())

    def test_unknown_and_modified_files_block_all_writes(self):
        path = manage("install", ["claude"], self.root)[0][0]
        (path / "SKILL.md").write_text("local instructions")
        for cmd in ["install", "uninstall"]:
            with self.assertRaises(ValueError):
                manage(cmd, ["all"], self.root)
        self.assertFalse((self.root / ".agents").exists())
        self.assertEqual((path / "SKILL.md").read_text(), "local instructions")
        self.assertEqual(manage("doctor", ["claude"], self.root)[0][1], "conflict")
        with self.assertRaises(ValueError):
            manage("install", ["../elsewhere"], self.root)

    def test_symlinks_fail_closed(self):
        peer = self.root / "outside"
        peer.mkdir()
        try:
            (self.root / ".agents").symlink_to(peer, target_is_directory=True)
        except OSError:
            self.skipTest("no symlink permission")
        with self.assertRaises(ValueError):
            manage("install", ["codex"], self.root)
        self.assertFalse(any(peer.iterdir()))
        path = manage("install", ["claude"], self.root)[0][0]
        external = peer / "hold"
        (path / "SKILL.md").rename(external)
        (path / "SKILL.md").symlink_to(external)
        with self.assertRaises(ValueError):
            manage("uninstall", ["claude"], self.root)
        self.assertTrue(external.is_file())

    def test_cli_home_and_dry_run(self):
        with (
            patch.object(Path, "home", return_value=self.root),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(["doctor", "codex", "--user"]), 1)
            self.assertEqual(main(["install", "codex", "--user", "--dry-run"]), 0)
            self.assertFalse(any(self.root.iterdir()))
            self.assertEqual(main(["install", "codex", "--user"]), 0)
            self.assertEqual(main(["doctor", "codex-app", "--user"]), 0)
            self.assertEqual(main(["uninstall", "codex", "--user"]), 0)
            self.assertEqual(main(["doctor", "codex", "--user"]), 1)
