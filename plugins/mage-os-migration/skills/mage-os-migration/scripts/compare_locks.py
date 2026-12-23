#!/usr/bin/env python3
"""Compare the composer.lock before and after a Mage-OS resolution.

Usage: compare_locks.py <before.lock> <after.lock>

Reads two files, prints JSON, changes nothing. A magento/* package counts
as kept when a package in the new lock replaces it or when mage-os/* has a
package of the same name.
"""
import json
import sys

STORE_TYPES = ("magento2-", "metapackage")


def load(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    # Production packages only: dev tools don't change what the store does.
    return {p["name"].lower(): p for p in data.get("packages", [])}


def compare(before, after):
    replaced = {name.lower() for p in after.values() for name in p.get("replace", {})}
    # magento2-base is renamed without a "replace", so match on the name too.
    replaced |= {"magento/" + n[len("mage-os/"):] for n in after if n.startswith("mage-os/")}

    def in_store(package):
        # Some modules are typed "library"; registration.php gives them away.
        files = package.get("autoload", {}).get("files", [])
        return (package.get("type", "library").startswith(STORE_TYPES)
                or any(f.endswith("registration.php") for f in files))

    return {
        # Gone from the store: features the merchant may be using.
        "removed": {n: p["version"] for n, p in sorted(before.items())
                    if in_store(p) and n not in after and n not in replaced},
        # New code: mage-os/* packages that replace nothing, and third-party modules.
        "added": {n: p["version"] for n, p in sorted(after.items())
                  if in_store(p) and n not in before
                  and n.replace("mage-os/", "magento/", 1) not in before
                  and not any(r.lower() in before for r in p.get("replace", {}))},
        "changed_third_party": {
            n: [p["version"], after[n]["version"]] for n, p in sorted(before.items())
            if in_store(p) and n in after and after[n]["version"] != p["version"]},
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(json.dumps(compare(load(sys.argv[1]), load(sys.argv[2])), indent=2))
