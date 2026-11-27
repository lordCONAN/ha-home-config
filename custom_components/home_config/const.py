"""Constants for Home config."""

DOMAIN = "home_config"

# Bump this whenever the Python code changes (not for YAML-only changes).
# When the copy on disk is newer than the running one, a "restart required"
# repair is raised, because HA only loads new Python code on restart.
CODE_REVISION = 1

# How often to look for new bundle files (after a HACS update) or changed settings.
CHECK_INTERVAL_SECONDS = 60

# Settings, filled in by the setup dialog. Each one replaces ${key} in the bundle.
CONF_PERSON_1 = "person_1"
CONF_PERSON_1_NOTIFY = "person_1_notify"
CONF_PERSON_1_TRACKER = "person_1_tracker"
CONF_PERSON_2 = "person_2"
CONF_PERSON_2_NOTIFY = "person_2_notify"
CONF_PERSON_2_TRACKER = "person_2_tracker"
CONF_ANNOUNCE_NOTIFY = "announce_notify"
CONF_ANNOUNCE_ALL_NOTIFY = "announce_all_notify"
CONF_WLED_HOST = "wled_host"
CONF_EXTERNAL_URL = "external_url"  # optional; blank = Nabu Casa / HA external URL

ENTITY_SETTINGS = {
    CONF_PERSON_1: "person",
    CONF_PERSON_2: "person",
    CONF_PERSON_1_TRACKER: "device_tracker",
    CONF_PERSON_2_TRACKER: "device_tracker",
}
NOTIFY_SETTINGS = [
    CONF_PERSON_1_NOTIFY,
    CONF_PERSON_2_NOTIFY,
    CONF_ANNOUNCE_NOTIFY,
    CONF_ANNOUNCE_ALL_NOTIFY,
]
TEXT_SETTINGS = [CONF_WLED_HOST]
OPTIONAL_SETTINGS = [CONF_EXTERNAL_URL]

# Where the rendered files go, relative to the HA config folder.
# packages/ is picked up by "packages: !include_dir_named packages" (it's recursive).
OUT_PACKAGES = ("packages", "home_config")
OUT_TEMPLATES = ("custom_templates",)
OUT_DASHBOARDS = ("home_config",)
MANAGED_PREFIX = "hc_"
