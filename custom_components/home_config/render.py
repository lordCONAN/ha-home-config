"""Fill the ${placeholders} in the bundle. No Home Assistant imports, so it can be tested on its own."""

from __future__ import annotations

from pathlib import Path
import re

PLACEHOLDER = re.compile(r"\$\{([a-z0-9_]+)\}")

# bundle sub-folder -> (file pattern, output folder key)
BUNDLE_PARTS = {
    "packages": ("*.yaml", "packages"),
    "custom_templates": ("*.jinja", "templates"),
    "dashboards": ("*.yaml", "dashboards"),
}


class MissingSetting(Exception):
    """A bundle file uses a ${placeholder} that has no value."""


def fill(text: str, values: dict[str, str], source: str) -> str:
    """Replace every ${key}. Unknown or empty keys are an error, never left in."""

    def _sub(match: re.Match[str]) -> str:
        key = match.group(1)
        value = values.get(key)
        if value is None or str(value).strip() == "":
            raise MissingSetting(f"{source} needs a value for '{key}'")
        return str(value).strip()

    return PLACEHOLDER.sub(_sub, text)


def render_bundle(bundle_dir: Path, values: dict[str, str]) -> dict[str, dict[str, str]]:
    """Return {output_key: {file_name: filled-in text}} for every bundle file."""
    out: dict[str, dict[str, str]] = {}
    for part, (pattern, key) in BUNDLE_PARTS.items():
        files = out.setdefault(key, {})
        for path in sorted((bundle_dir / part).glob(pattern)):
            files[path.name] = fill(path.read_text(encoding="utf-8"), values, f"{part}/{path.name}")
    return out


def placeholders_used(bundle_dir: Path) -> set[str]:
    """Every ${key} the bundle uses (for checking the settings cover them all)."""
    used: set[str] = set()
    for part, (pattern, _key) in BUNDLE_PARTS.items():
        for path in (bundle_dir / part).glob(pattern):
            used.update(PLACEHOLDER.findall(path.read_text(encoding="utf-8")))
    return used
