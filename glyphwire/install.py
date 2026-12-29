"""Install an explicit skill without editing user configuration or running a host."""

from importlib.resources import files as package_files
from pathlib import Path

SHARED = (
    "shared",
    "codex",
    "codex-app",
    "antigravity",
    "cursor",
    "copilot",
    "deepseek",
    "muse",
    "opencode",
    "gemini",
    "vibe",
)
TARGETS = {**dict.fromkeys(SHARED, ".agents"), "claude": ".claude", "cline": ".cline"}
ALIASES = {
    "cline-cli": "cline",
    "claude-code": "claude",
    "github-copilot": "copilot",
    "deepseek-harness": "deepseek",
    "dsh": "deepseek",
    "muse-code": "muse",
    "gemini-cli": "gemini",
    "mistral-vibe": "vibe",
}
CHOICES = (*TARGETS, *ALIASES, "all")
MARKER = ".glyphwire-managed"


def resource_root():
    installed = package_files("glyphwire").joinpath("skill_data")
    if installed.is_dir():
        return installed
    return Path(__file__).resolve().parents[1] / "skills" / "glyphwire"


def files(host):
    source = resource_root()
    text = (source / "SKILL.md").read_text(encoding="utf-8")
    if host == ".claude":
        text = text.replace(
            "name: glyphwire\n", "name: glyphwire\ndisable-model-invocation: true\n", 1
        )
    contents = {"SKILL.md": text.encode(), MARKER: b"glyphwire-managed-v1\n"}
    if host == ".agents":
        contents["agents/openai.yaml"] = (source / "agents/openai.yaml").read_bytes()
    return contents


def _link(p):
    return p.is_symlink() or getattr(p, "is_junction", lambda: False)()


def _status(root, host, expected):
    for parent in (root / host, root / host / "skills"):
        if _link(parent) or (parent.exists() and not parent.is_dir()):
            return "conflict"
    dest = root / host / "skills" / "glyphwire"
    if _link(dest):
        # The source checkout carries a checked-in link. Never remove or follow other links.
        try:
            source = resource_root()
            if (
                host == ".agents"
                and isinstance(source, Path)
                and dest.resolve(strict=True) == source.resolve(strict=True)
            ):
                return "bundled"
        except (OSError, RuntimeError):
            pass
        return "conflict"
    if not dest.exists():
        return "missing"
    if not dest.is_dir():
        return "conflict"
    for name, data in expected.items():
        file = dest / name
        if (
            _link(file.parent)
            or _link(file)
            or not file.is_file()
            or file.stat().st_size != len(data)
            or file.read_bytes() != data
        ):
            return "conflict"
    return "installed"


def _create(folder, expected):
    # Never merge with an existing directory, including one created after preflight.
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir()
    made = []
    try:
        for name, data in expected.items():
            file = folder / name
            if file.parent != folder:
                file.parent.mkdir()
            with file.open("xb") as out:
                made.append(file)
                out.write(data)
    except OSError:
        for file in reversed(made):
            file.unlink(missing_ok=True)
        _empty(folder)
        raise


def _empty(folder):
    for directory in (folder / "agents", folder):
        try:
            directory.rmdir()
        except OSError:
            # Any unrecognized files and directories remain in place.
            pass


def manage(command, targets, root, *, dry_run=False):
    if command not in ("install", "uninstall", "doctor"):
        raise ValueError("unknown skill operation")
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("choose an existing project directory")
    hosts = set()
    for name in targets or ("shared",):
        if name == "all":
            hosts.update(TARGETS.values())
        elif name in CHOICES:
            hosts.add(TARGETS[ALIASES.get(name, name)])
        else:
            raise ValueError("unknown skill target")
    plan = []
    for host in sorted(hosts):
        expected = files(host)
        target = root / host / "skills" / "glyphwire"
        state = _status(root, host, expected)
        if command != "doctor" and state == "conflict":
            raise ValueError(
                f"Refusing to change a symlink, modified skill or unowned path at {target}"
            )
        plan.append((host, target, expected, state))
    rows = []
    for host, target, expected, state in plan:
        if command == "install" and state == "missing":
            if not dry_run:
                _create(target, expected)
            state = "would install" if dry_run else "installed"
        elif command == "uninstall" and state == "installed":
            if not dry_run:
                if _status(root, host, expected) != "installed":
                    raise ValueError(f"Skill changed during removal at {target}")
                for name in expected:
                    (target / name).unlink()
                _empty(target)
            state = "would remove" if dry_run else "removed"
        rows.append((target, state))
    return rows


def run(args):
    root = Path.home() if args.user else Path(args.project or ".")
    try:
        rows = manage(args.command, args.targets, root, dry_run=args.dry_run)
    except (OSError, ValueError, RuntimeError) as e:
        raise SystemExit(f"glyphwire: {e}") from e
    for target, state in rows:
        print(f"{state:14} {target}")
    if args.command == "doctor":
        return int(any(state not in {"installed", "bundled"} for _, state in rows))
    return 0
