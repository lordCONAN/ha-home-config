"""Write the filled-in bundle into the HA config folder, check it, and reload."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.check_config import async_check_ha_config_file
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .const import (
    CONF_EXTERNAL_URL,
    MANAGED_PREFIX,
    SETTING_DEFAULTS,
    OUT_DASHBOARDS,
    OUT_PACKAGES,
    OUT_TEMPLATES,
)
from .render import MissingSetting, render_bundle

_LOGGER = logging.getLogger(__name__)

BUNDLE_DIR = Path(__file__).parent / "bundle"
NOTIFICATION_ID = "home_config_apply"


def settings_for(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, str]:
    """Setup-dialog values (options override data), plus the external URL."""
    values = {**SETTING_DEFAULTS, **entry.data, **entry.options}
    for key, default in SETTING_DEFAULTS.items():
        if values.get(key) is None:
            values[key] = default
    # Lists (window sensors) are written as a Jinja list literal, e.g. ['binary_sensor.a'].
    values = {k: (repr([str(x) for x in v]) if isinstance(v, (list, tuple)) else v) for k, v in values.items()}
    if isinstance(values.get("window_delay_minutes"), float):
        values["window_delay_minutes"] = int(values["window_delay_minutes"])
    url = (values.get(CONF_EXTERNAL_URL) or "").strip()
    if not url:
        try:
            # Nabu Casa remote URL if you have it, otherwise HA's external URL.
            url = get_url(hass, allow_internal=False, allow_ip=False, prefer_cloud=True)
        except NoURLAvailableError:
            url = ""
    values[CONF_EXTERNAL_URL] = url.rstrip("/")
    return values


def _out_dirs(hass: HomeAssistant) -> dict[str, Path]:
    return {
        "packages": Path(hass.config.path(*OUT_PACKAGES)),
        "templates": Path(hass.config.path(*OUT_TEMPLATES)),
        "dashboards": Path(hass.config.path(*OUT_DASHBOARDS)),
    }


def _digest(rendered: dict[str, dict[str, str]]) -> str:
    h = hashlib.sha256()
    for key in sorted(rendered):
        for name in sorted(rendered[key]):
            h.update(f"{key}/{name}\0{rendered[key][name]}\0".encode())
    return h.hexdigest()


def _current_files(dirs: dict[str, Path]) -> dict[Path, str]:
    """Every file this integration manages that is on disk now."""
    found: dict[Path, str] = {}
    for key, folder in dirs.items():
        pattern = "*.jinja" if key == "templates" else "*.yaml"
        if folder.is_dir():
            for path in folder.glob(f"{MANAGED_PREFIX}{pattern}"):
                found[path] = path.read_text(encoding="utf-8")
    return found


def _wanted_files(dirs: dict[str, Path], rendered: dict[str, dict[str, str]]) -> dict[Path, str]:
    return {dirs[key] / name: text for key, files in rendered.items() for name, text in files.items()}


def _write(current: dict[Path, str], wanted: dict[Path, str]) -> None:
    for path in current.keys() - wanted.keys():
        path.unlink()
    for path, text in wanted.items():
        if current.get(path) != text:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")


async def _config_errors(hass: HomeAssistant) -> list[str]:
    result = await async_check_ha_config_file(hass)
    return [str(err.message) for err in result.errors]


class Applier:
    """Keeps the files on disk in line with the bundle and the settings."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.dirs = _out_dirs(hass)
        self._rejected: str | None = None  # digest of a version that failed its check

    async def async_sync(self, force: bool = False) -> None:
        """Apply the bundle if what's on disk differs from what it should be."""
        hass = self.hass
        try:
            rendered = await hass.async_add_executor_job(
                render_bundle, BUNDLE_DIR, settings_for(hass, self.entry)
            )
        except MissingSetting as err:
            self._notify("Home config: setting missing", f"{err}. Open Settings > Home config > Configure.")
            return

        digest = _digest(rendered)
        if digest == self._rejected and not force:
            return  # already failed its check; wait for a new version or new settings

        current = await hass.async_add_executor_job(_current_files, self.dirs)
        wanted = _wanted_files(self.dirs, rendered)
        if current == wanted and not force:
            return

        before = await _config_errors(hass)
        await hass.async_add_executor_job(_write, current, wanted)
        after = await _config_errors(hass)
        new_errors = [e for e in after if e not in before]

        if new_errors:
            # Put the previous files back, so the running setup isn't broken on next restart.
            await hass.async_add_executor_job(_write, wanted, current)
            self._rejected = digest
            errors = "\n".join(f"- {e}" for e in new_errors[:10])
            self._notify(
                "Home config: update NOT applied",
                f"The new files failed Home Assistant's configuration check, so the previous "
                f"version is still in place.\n\n{errors}",
            )
            _LOGGER.error("New bundle failed the config check: %s", new_errors)
            return

        self._rejected = None
        await hass.services.async_call("homeassistant", "reload_custom_templates", blocking=True)
        await hass.services.async_call("homeassistant", "reload_all", blocking=True)
        changed = sorted(p.name for p in (wanted.keys() | current.keys()) if wanted.get(p) != current.get(p))
        self._notify(
            "Home config: applied",
            "Checked and reloaded. Changed: " + (", ".join(changed) or "nothing"),
        )
        _LOGGER.info("Applied bundle, changed: %s", changed)

    def _notify(self, title: str, message: str) -> None:
        persistent_notification.async_create(self.hass, message, title=title, notification_id=NOTIFICATION_ID)
