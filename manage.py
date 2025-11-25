#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
import platform
import subprocess
from pathlib import Path


def main() -> None:
    """Run administrative tasks."""
    # Set library path for WeasyPrint on macOS (needs to be done before Django imports)
    if platform.system() == "Darwin":  # macOS
        try:
            # Get Homebrew prefix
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
            # Homebrew not found or not in PATH, skip
            pass
    
    dotenv_path = Path(__file__).resolve().parent / ".env"
    if dotenv_path.exists():
        from dotenv import load_dotenv

        load_dotenv(dotenv_path)

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "steelquote.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and available on your PYTHONPATH environment variable? Did you forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
