"""ASGI config."""
from __future__ import annotations

import os
import platform
import subprocess

# Set library path for WeasyPrint on macOS (needs to be done before Django imports)
if platform.system() == "Darwin":  # macOS
    try:
        brew_prefix = subprocess.run(
            ["brew", "--prefix"],
            capture_output=True,
            text=True,
            check=True
        ).stdout.strip()
        
        lib_path = os.path.join(brew_prefix, "lib")
        current_path = os.environ.get("DYLD_FALLBACK_LIBRARY_PATH", "")
        
        if lib_path not in current_path:
            if current_path:
                os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = f"{lib_path}:{current_path}"
            else:
                os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = lib_path
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "steelquote.settings")

application = get_asgi_application()
