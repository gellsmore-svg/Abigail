"""Fetch exact reviewed suppliers into an explicit isolated directory."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[1] / "design-work" / "initial-product-iomr" / "m2-supplier-pins.json"


def git(*arguments):
    return subprocess.check_output(["git", *arguments], text=True, timeout=120).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    destination = args.destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    for name, pin in json.loads(MANIFEST.read_text()).items():
        checkout = destination / name
        revision = pin["revision"]
        if checkout.exists() or checkout.is_symlink():
            if checkout.is_symlink() or git("-C", checkout, "rev-parse", "HEAD") != revision:
                raise ValueError(f"Use a new destination for {name} at {revision}.")
            if git("-C", checkout, "status", "--porcelain", "--", "src"):
                raise ValueError(f"Use a clean destination for {name}.")
        else:
            with tempfile.TemporaryDirectory(prefix=f".{name}-", dir=destination) as temporary:
                staged = Path(temporary) / "checkout"
                staged.mkdir()
                git("-C", staged, "init", "--quiet")
                url = f"https://github.com/{pin['repository']}.git"
                git("-C", staged, "fetch", "--depth=1", url, revision)
                git("-C", staged, "checkout", "--quiet", "--detach", "FETCH_HEAD")
                if git("-C", staged, "rev-parse", "HEAD") != revision:
                    raise ValueError(f"Fetched revision differs for {name}.")
                staged.rename(checkout)
        print(f"{name} {revision} {checkout}")


if __name__ == "__main__":
    main()
