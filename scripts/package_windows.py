"""Build and verify the Windows source package without running application code."""

import argparse
from hashlib import file_digest, sha256
import ntpath
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "scripts/windows-package-files.txt"
PRIVATE = re.compile(
    rb"sk-(?:proj-)?[A-Za-z0-9_-]{25,}|gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,}|"
    rb"AKIA[A-Z0-9]{16}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|"
    rb"[A-Za-z]:[\\/]Users[\\/][A-Za-z0-9_]+[\\/]|https?://[^/\s:@]+:[^/\s@]+@"
)
FORBIDDEN = {
    ".git", ".next", ".venv", "node_modules", "storage", "credentials", "secrets",
    "__pycache__", "codex-evidence", "tests", "cache", "logs", "uploads", "dist",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def path_parts(name):
    parts = name.split("/")
    require(all(part and part not in {".", ".."} and not ntpath.isreserved(part)
                and not part.endswith((".", " ")) for part in parts)
            and "\\" not in name and ":" not in name, "Unsafe archive or policy path.")
    return parts


def check_policy_path(name):
    parts = path_parts(name)
    require(not FORBIDDEN.intersection(piece.lower() for piece in parts), "Excluded directory in package policy.")
    suffix = PurePosixPath(name).suffix.lower()
    if name in {"VERSION", "LICENSE", "frontend/.env.example"}:
        return
    if suffix == ".csv":
        require(name.startswith("data/samples/"), "Dataset outside the synthetic sample directory.")
    require(suffix in {".py", ".sql", ".js", ".mjs", ".json", ".css", ".svg", ".md", ".txt", ".bat", ".csv"},
            "Excluded file type in package policy.")
    require(not any(piece.startswith(".") for piece in parts), "Hidden configuration in package policy.")


def source_bytes(name):
    path = ROOT.joinpath(*name.split("/"))
    for item in (path, *path.parents):
        if item == ROOT:
            break
        info = item.lstat()
        require(not item.is_symlink() and not item.is_junction()
                and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
                f"Redirected package source: {name}")
    require(path.is_file() and path.stat().st_nlink == 1, f"Unsafe package source: {name}")
    return path.read_bytes()


def digest(data):
    return sha256(data).hexdigest()


def scan(name, data):
    require(b"\x00" not in data and not PRIVATE.search(data), f"Privacy screening failed: {name}")


def inputs():
    version = source_bytes("VERSION").decode().strip()
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "VERSION must contain a numeric release version.")
    folder = f"AI-Business-Analyst-v{version}"
    names = POLICY.read_text(encoding="utf-8").splitlines()
    require(len({name.casefold() for name in names}) == len(names), "Duplicate package policy entry.")
    require({"VERSION", "README.txt", "README.md", "LICENSE", "THIRD-PARTY-NOTICES.md", "setup.bat",
             "start.bat", "stop.bat", "backend/requirements.txt", "frontend/package-lock.json"} <= set(names),
            "Package policy is missing a required file.")
    require(any(name.startswith("data/samples/") and name.endswith(".csv") for name in names),
            "Package policy is missing a synthetic sample.")
    entries = {}
    for name in sorted(names):
        check_policy_path(name)
        data = source_bytes(name)
        scan(name, data)
        entries[f"{folder}/{name}"] = data
    return folder, entries


def manifest(entries):
    return "".join(f"{digest(data)}  {name}\n" for name, data in entries.items()).encode()


def archive_digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def validate(archive, folder, entries, inventory=None, checksums=None):
    require(archive.name == folder + ".zip", "Archive filename does not match VERSION.")
    with ZipFile(archive) as package:
        infos = package.infolist()
        seen = set()
        for info in infos:
            name = info.orig_filename
            path_parts(name)
            require(not info.is_dir() and stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG),
                    "Unexpected archive file type.")
            require(name.casefold() not in seen, "Duplicate archive entry.")
            seen.add(name.casefold())
            require(name in entries, "Unexpected archive entry.")
            require(info.file_size == len(entries[name]), "Archive entry size differs from source.")
            data = package.read(info)
            scan(name, data)
            require(data == entries[name], "Archive entry bytes differ from source.")
        require(len(seen) == len(entries), "Archive is missing required files.")
    if inventory is not None:
        require(sorted(inventory.read_bytes().splitlines()) == sorted(manifest(entries).splitlines()), "Inventory mismatch.")
    actual = archive_digest(archive)
    if checksums is not None:
        require(checksums.read_bytes().splitlines() == [f"{actual}  {archive.name}".encode()],
                "Archive SHA-256 checksum mismatch.")
    print(f"{archive.name}: {archive.stat().st_size:,} bytes, {len(entries)} files, SHA-256 {actual}")
    return actual


def create(output, folder, entries):
    require(not output.exists() and not output.is_symlink() and not output.is_junction(),
            "Output directory already exists. Choose a new directory.")
    with TemporaryDirectory() as temporary:
        archive = Path(temporary) / (folder + ".zip")
        with ZipFile(archive, "x") as package:
            for name, data in entries.items():
                member = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                member.create_system = 3
                member.external_attr = (stat.S_IFREG | 0o644) << 16
                package.writestr(member, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        checksum = validate(archive, folder, entries)
        output.mkdir()
        with archive.open("rb") as source, (output / archive.name).open("xb") as target:
            shutil.copyfileobj(source, target)
        with (output / (folder + ".inventory.txt")).open("xb") as stream:
            stream.write(manifest(entries))
        with (output / "SHA256SUMS.txt").open("xb") as stream:
            stream.write(f"{checksum}  {archive.name}\n".encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("create")
    build.add_argument("output", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("archive", type=Path)
    verify.add_argument("--inventory", type=Path)
    verify.add_argument("--checksums", type=Path)
    verify.add_argument("--expected-sha256")
    args = parser.parse_args()
    try:
        folder, entries = inputs()
        if args.command == "create":
            create(args.output, folder, entries)
        else:
            actual = validate(args.archive, folder, entries, args.inventory, args.checksums)
            if args.expected_sha256 is not None:
                require(actual == args.expected_sha256.lower(), "Archive SHA-256 does not match the expected value.")
    except (OSError, ValueError, BadZipFile, RuntimeError) as error:
        print(f"Release check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
