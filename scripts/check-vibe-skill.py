"""Loaded only by check-clients.py, in a temporary project with Mistral Vibe installed."""

from pathlib import Path

from vibe.core.config import VibeConfigSchema
from vibe.core.config.harness_files import HarnessFilesManager, init_harness_files_manager
from vibe.core.skills.manager import SkillManager
from vibe.core.skills.models import SkillScope


def main():
    root = Path.cwd()
    init_harness_files_manager("user", "project")
    schema = VibeConfigSchema()
    files = HarnessFilesManager(sources=("user", "project"), cwd=root)
    if SkillManager(lambda: schema, harness_files=files).get_skill("glyphwire") is not None:
        raise ValueError("discovered in an untrusted project")
    # The trust decision applies to the test process only.
    trusted = SkillManager(lambda: schema, harness_files=files.trusting(root))
    skill = trusted.get_skill("glyphwire")
    expected = root / ".agents/skills/glyphwire/SKILL.md"
    if (
        skill is None
        or skill.scope != SkillScope.PROJECT
        or not skill.user_invocable
        or skill.model_invocable
        or skill.skill_path != expected
        or skill.prompt.strip() != expected.read_text(encoding="utf-8").split("---", 2)[2].strip()
        or trusted.config_issues
    ):
        raise ValueError("unexpected skill or invocation policy")
    print("PASS trusted project only, explicit invocation, exact prompt")


if __name__ == "__main__":
    main()
