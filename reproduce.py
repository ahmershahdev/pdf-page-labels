"""Verify the archived inputs and rebuild 20 manuscript files and four extra tables."""

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STUDY = ROOT / "study"
MANIFEST = "fdbd1b6eaf0a48d1c828543368925e782e968601d082586595438611af5a2f6a"


def verify(path, expected, *, normalize=False):
    content = path.read_bytes()
    if normalize:
        content = content.replace(b"\r\n", b"\n")
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch: {path.relative_to(ROOT)}")


def check_files(manifest, *, tables=False):
    expected = set()
    for line in manifest.read_text(encoding="ascii").splitlines():
        digest, filename = line.split("  ", 1)
        path = STUDY / filename
        verify(path, digest, normalize=tables)
        expected.add(path)
    if tables and expected != set((STUDY / "generated").glob("*.tex")):
        raise ValueError("The generated TeX file list differs from tables.sha256")
    return len(expected)


def main():
    manifest = STUDY / "SHA256SUMS.txt"
    verify(manifest, MANIFEST)
    count = check_files(manifest)
    print(f"Verified {count} files against the Zenodo manifest.", flush=True)
    for script in ("recalculate.py", "sensitivity.py", "make_tables.py"):
        subprocess.run([sys.executable, "-I", "-B", str(STUDY / script)], check=True)
    count = check_files(ROOT / "tables.sha256", tables=True)
    print(f"Verified {count} generated TeX files in study/generated/.")


if __name__ == "__main__":
    main()
