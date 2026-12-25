"""Fetch the exact reviewed suppliers into an explicit directory, for development and CI.

    python scripts/bootstrap-m2.py DIRECTORY [--tools] [--env]

``--env`` prints the ABIGAIL_M2_*_ROOT assignments the tests read. An ordinary
installation uses ``abigail setup`` instead.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from abigail import installer, suppliers  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--tools", action="store_true", help="also fetch SCL, used only by modelling checks")
    parser.add_argument("--env", action="store_true")
    args = parser.parse_args()
    destination = args.destination.resolve()
    names = suppliers.MANIFEST if args.tools else suppliers.RUNTIME
    found = installer.fetch_all(names, lambda name: destination / name)
    for name in set(names) - set(found):
        print(f"{name} could not be fetched. {suppliers.MANIFEST[name]['may_be_missing']} Its tests are skipped.", file=sys.stderr)
    for name, checkout in found.items():
        if args.env:
            print(f"ABIGAIL_M2_{name.upper()}_ROOT={checkout}")
            if name == "tirzah":
                print(f"ABIGAIL_TIRZAH_ROOT={checkout}")
        else:
            print(f"{name} {suppliers.revision(name)} {checkout}")


if __name__ == "__main__":
    main()
