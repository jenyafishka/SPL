import os
from .messages import MESSAGES

DEFAULTS = {
    "lang": "en",
    "build_exe": "true",
    "run_program": "true",
    "clear_on_enter": "true",
    "show_exit_code": "true",
    "exe_pause": "true",
    "exe_name": "auto",
    "exe_output": "dist",
    "exe_onefile": "true",
    "libs_dir": "libs",
    "loop_limit": "1000000",
}


def parse_config_text(text):
    values = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        for marker in ("//", "#"):
            idx = line.find(marker)
            if idx != -1:
                line = line[:idx].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip().lower()
        val = val.strip().strip('"').strip("'")
        if key:
            values[key] = val
    return values


class Config:
    def __init__(self, values=None, path=None):
        self.values = dict(DEFAULTS)
        if values:
            self.values.update(values)
        self.path = path

    def get(self, key, default=None):
        return self.values.get(key.lower(), default)

    def get_bool(self, key):
        val = str(self.get(key, "")).strip().lower()
        if val in ("1", "true", "yes", "on"):
            return True
        if val in ("0", "false", "no", "off"):
            return False
        return str(DEFAULTS.get(key.lower(), "true")).lower() in ("1", "true", "yes", "on")

    def get_int(self, key, minimum=1):
        try:
            return max(minimum, int(str(self.get(key, DEFAULTS.get(key))).strip()))
        except (TypeError, ValueError):
            return max(minimum, int(DEFAULTS.get(key, minimum)))

    @property
    def lang(self):
        lang = str(self.get("lang", "en")).strip().lower()
        return lang if lang in MESSAGES else "en"


def load_config(base_dir=None, filename="spl.config"):
    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(base_dir, filename)
    values = {}
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            values = parse_config_text(f.read())
    return Config(values, path)
