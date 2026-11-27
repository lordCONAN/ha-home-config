"""Home config: installs this repo's YAML packages, macros and dashboard into HA.

The repo only holds generic files with ${placeholders}. Your own details (people, phones,
announcement targets, WLED address) come from the setup dialog and are filled in here,
so they never need to be in the repo.

On start, every minute after that, and when you change the settings, the files are
rendered and compared with what's on disk. If anything differs (e.g. HACS downloaded a
new version) they're written, checked with HA's configuration check and reloaded. If the
check fails, the previous files are put back.
"""

from __future__ import annotations

from datetime import timedelta
import logging
from pathlib import Path
import re

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import CoreState, HomeAssistant, ServiceCall
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_interval

from .apply import Applier
from .const import CHECK_INTERVAL_SECONDS, CODE_REVISION, DOMAIN

_LOGGER = logging.getLogger(__name__)
_REVISION_RE = re.compile(r"^CODE_REVISION\s*=\s*(\d+)", re.MULTILINE)


def _revision_on_disk() -> int:
    text = (Path(__file__).parent / "const.py").read_text(encoding="utf-8")
    match = _REVISION_RE.search(text)
    return int(match.group(1)) if match else CODE_REVISION


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    applier = Applier(hass, entry)
    entry.runtime_data = applier

    async def _check(*_args) -> None:
        if await hass.async_add_executor_job(_revision_on_disk) != CODE_REVISION:
            ir.async_create_issue(
                hass,
                DOMAIN,
                "restart_required",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="restart_required",
            )
        await applier.async_sync()

    async def _start(*_args) -> None:
        await _check()
        entry.async_on_unload(
            async_track_time_interval(hass, _check, timedelta(seconds=CHECK_INTERVAL_SECONDS))
        )

    # Wait until HA has finished starting before checking / reloading anything.
    if hass.state is CoreState.running:
        hass.async_create_task(_start())
    else:
        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _start))

    async def _apply_now(_call: ServiceCall) -> None:
        await applier.async_sync(force=True)

    hass.services.async_register(DOMAIN, "apply", _apply_now)
    entry.async_on_unload(entry.add_update_listener(_settings_changed))
    ir.async_delete_issue(hass, DOMAIN, "restart_required")
    return True


async def _settings_changed(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await entry.runtime_data.async_sync()


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # The installed files are left in place, so removing the integration doesn't
    # suddenly delete your automations. Delete packages/home_config/ yourself if wanted.
    hass.services.async_remove(DOMAIN, "apply")
    return True
