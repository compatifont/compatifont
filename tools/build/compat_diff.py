"""compat_diff.py OLD NEW: the items of two compatifont checks (the TOML that `compatifont check
--out` writes) that differ, with both values; prints the count of items and of equal items, and
exits 1 when an item differs, to show that two builds of a face stand the same to the Office face.

`python3 -I -B compat_diff.py OLD NEW`
"""
import sys
import tomllib


def main():
    old, new = (tomllib.load(open(path, "rb"))["items"] for path in sys.argv[1:3])
    names = sorted(set(old) | set(new))
    differ = [name for name in names if old.get(name) != new.get(name)]
    print(f"{len(names)} items, {len(names) - len(differ)} equal, {len(differ)} differ")
    for name in differ:
        a, b = old.get(name, {}), new.get(name, {})
        print(f"  {name}: " + ", ".join(f"{key} {a.get(key)} -> {b.get(key)}"
                                        for key in sorted(set(a) | set(b)) if a.get(key) != b.get(key)))
    sys.exit(1 if differ else 0)


if __name__ == "__main__":
    main()
