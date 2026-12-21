"""Package the firebird-base agent skill for distribution."""

from pathlib import Path
from runpy import run_path
from zipfile import ZIP_DEFLATED, ZipFile


def main() -> None:
    """Write a ZIP with the skill directory at its root."""
    root = Path(__file__).resolve().parent.parent
    skill = root / "src" / "firebird" / "base" / ".agents" / "skills" / "firebird-base"
    if not (skill / "SKILL.md").is_file():
        raise FileNotFoundError(skill / "SKILL.md")
    version = run_path(str(root / "src" / "firebird" / "base" / "__about__.py"))["__version__"]
    archive_path = root / "dist" / f"firebird-base-{version}-skill.zip"
    archive_path.parent.mkdir(exist_ok=True)

    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(skill.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(skill.parent))


if __name__ == "__main__":
    main()
