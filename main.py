"""Sandbox entrypoint: copy the bind receipt to the output directory."""
import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "PREDICTED.json")
    if not os.path.exists(source):
        source = "/bot/PREDICTED.json"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "PREDICTED.json")
    shutil.copyfile(source, target)
    return 0 if os.path.getsize(target) > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
