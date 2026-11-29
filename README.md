# Home config

A Home Assistant custom integration that installs a set of YAML packages, Jinja macros and
a dashboard, kept up to date through HACS.

The repo holds **only generic logic**. Anything specific to a household (people, phones,
speakers, device addresses, remote URL) is a `${placeholder}`, filled in from the
integration's setup dialog and stored in Home Assistant only.

## What it installs

| Package | Does |
|---|---|
| `hc_blinds` | Sun-tracking blinds with manual-override detection and a timed summer mode |
| `hc_climate` | Two aircons, each Automatic / Timer / Off per season; winter heating pauses while a window is open |
| `hc_vacation` | Vacation mode: frost protection, pre-heat before return, early-return trigger |
| `hc_washer` | "Washing is done" announcement and phone notifications (WashData or plug power) |
| `hc_mail` | Porch WLED lights and mail / parcel notifications from Frigate porch events |
| `hc_dry_run` | Dry-run switches and plan-vs-reality sensors |

Everything starts in **dry run**: nothing is moved, switched, announced or sent until you
turn on that group's live switch (`input_boolean.blinds_climate_live`, `washer_live`,
`mail_live`). In dry run the washer and mail groups log what they *would* have done to the
logbook. The **Dry run** dashboard shows all of it.

## Install (once)

1. Your `configuration.yaml` must load packages from the `packages` folder (sub-folders
   are included automatically):
   ```yaml
   homeassistant:
     packages: !include_dir_named packages
   ```
2. HACS → ⋮ → **Custom repositories** → add this repo's URL, type **Integration** →
   download **Home config** → restart Home Assistant.
3. Settings → Devices & services → **Add integration** → **Home config**, and pick your
   people, phones, speakers and WLED address, and optionally the window sensors per room
   (winter heating pauses while a window has been open a few minutes). The remote URL for notification links is
   taken from Nabu Casa / HA's external URL unless you enter one.
4. Optional, so the dashboard updates with each release, add to `configuration.yaml` and
   restart:
   ```yaml
   lovelace:
     dashboards:
       home-config-dry-run:
         mode: yaml
         title: Dry run
         icon: mdi:compare-horizontal
         show_in_sidebar: true
         filename: home_config/hc_dry_run.yaml
   ```

Files it writes, all prefixed `hc_`:

- `/config/packages/home_config/hc_*.yaml`
- `/config/custom_templates/hc_*.jinja`
- `/config/home_config/hc_*.yaml` (dashboard)

## Updating

HACS shows an update → **Update**. Within a minute the integration notices the new files,
runs Home Assistant's configuration check, and reloads automations, scripts, templates and
helpers. No restart is needed for YAML changes.

- If the check fails, the previous files are put back and a notification lists the errors.
- If the integration's own Python code changed, a **Restart required** repair appears.
  HACS always suggests a restart after an update; otherwise it isn't needed.
- To force a re-apply: action `home_config.apply`.

Changing your details later: Settings → Home config → **Configure**. They're re-applied
straight away.

## Development

- `tools/check_personal.py` refuses to publish if any file contains a term from a private
  deny list kept **outside** the repo, an e-mail address, a private IP or a Nabu Casa URL,
  or if the repo's commit e-mail isn't a GitHub noreply address.
- Enable it as a pre-push hook: `git config core.hooksPath tools/hooks`.
- Bump `CODE_REVISION` in `const.py` whenever Python code changes, and `version` in
  `manifest.json` for every release.
