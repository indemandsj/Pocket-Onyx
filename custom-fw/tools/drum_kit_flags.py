# SPDX-License-Identifier: GPL-3.0-only
"""Share the opt-in kit compiler flag between native builds and tests."""
import json
from pathlib import Path


def flags_for(path, grooves=None):
    flags = []
    for value, macro in ((path, "PA_DRUM_KIT_FILE"), (grooves, "PA_DRUM_PATTERNS_FILE")):
        if value is None:
            continue
        value = Path(value).resolve()
        if not value.is_file() or value.suffix.lower() != ".inc":
            raise ValueError(f"not an imported drum data header: {value}")
        flags.append("-D" + macro + "=" + json.dumps(str(value), ensure_ascii=False))
    return flags
