#!/usr/bin/env python3
"""Validate skill directory structure, frontmatter, and file safety."""

import os
import re
import sys

REPO_ROOT = os.getcwd()
SKILLS_ROOT = REPO_ROOT

MAX_FILE_BYTES = 1_000_000
MAX_FILES_PER_SKILL = 400

TEXT_SAMPLE_MAX_BYTES = 64 * 1024
MIN_PRINTABLE_RATIO = 0.8
UTF8_REPLACEMENT_WARN_RATIO = 0.02

DENY_FILENAMES = {
    ".env", ".env.local", ".env.production", ".env.development",
    ".npmrc", ".yarnrc", ".pypirc",
    "id_rsa", "id_ed25519", "known_hosts", "authorized_keys",
}

DENY_EXTENSIONS = {
    ".exe", ".dll", ".dmg", ".pkg", ".msi", ".bin", ".so",
    ".class", ".jar", ".pyc", ".o", ".a",
    ".zip", ".tar", ".gz", ".7z",
}

ALLOW_EXTENSIONS = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".graphql",
    ".css", ".html", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".py", ".sh", ".bash", ".zsh", ".sql",
}

ALLOW_FILENAMES = {
    "SKILL.md", "LICENSE", "NOTICE", "README", "README.md",
    "package.json", "package-lock.json", "pnpm-lock.yaml",
    "yarn.lock", ".gitignore",
}

MAGIC_SIGNATURES = [
    ("ELF",  bytes([0x7F, 0x45, 0x4C, 0x46])),
    ("PE",   bytes([0x4D, 0x5A])),
    ("ZIP",  bytes([0x50, 0x4B, 0x03, 0x04])),
    ("PDF",  bytes([0x25, 0x50, 0x44, 0x46])),
    ("PNG",  bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])),
    ("GZIP", bytes([0x1F, 0x8B])),
    ("WASM", bytes([0x00, 0x61, 0x73, 0x6D])),
]

IGNORE_DIRS_AT_ROOT = {".git", ".github", "scripts", "node_modules"}

had_failure = False


def fail(msg):
    global had_failure
    had_failure = True
    print(f"\u274c {msg}", file=sys.stderr)


def ok(msg):
    print(f"\u2705 {msg}")


def detect_magic(buf):
    for name, sig in MAGIC_SIGNATURES:
        if buf[:len(sig)] == sig:
            return name
    return None


def analyze_textlikeness(buf):
    nul_found = False
    printable = 0

    for b in buf:
        if b == 0:
            nul_found = True
        if (0x20 <= b <= 0x7E) or b in (0x09, 0x0A, 0x0D):
            printable += 1

    printable_ratio = printable / len(buf) if buf else 1.0

    try:
        text = buf.decode("utf-8", errors="replace")
    except Exception:
        text = ""
    replacement_count = text.count("\ufffd")
    replacement_ratio = replacement_count / len(text) if text else 0.0

    return nul_found, printable_ratio, replacement_ratio


def read_file_sample(abs_path, size_bytes):
    sample_size = min(TEXT_SAMPLE_MAX_BYTES, size_bytes)
    if sample_size <= 0:
        return b""
    with open(abs_path, "rb") as f:
        return f.read(sample_size)


def safe_join(base, target):
    resolved = os.path.normpath(os.path.join(base, target))
    if not resolved.startswith(os.path.normpath(base) + os.sep) and resolved != os.path.normpath(base):
        raise RuntimeError(f"Path traversal detected: {target}")
    return resolved


def parse_frontmatter(md):
    trimmed = md.lstrip("\ufeff")
    if not trimmed.startswith("---\n"):
        return None
    end = trimmed.find("\n---\n", 4)
    if end == -1:
        return None

    yaml_text = trimmed[4:end].rstrip()
    fm = {}
    current_key = None

    for raw_line in yaml_text.split("\n"):
        line = raw_line.rstrip("\r")
        if not line.strip():
            continue

        list_match = re.match(r"^\s*-\s+(.*)\s*$", line)
        if list_match and current_key:
            if not isinstance(fm.get(current_key), list):
                fm[current_key] = []
            fm[current_key].append(list_match.group(1))
            continue

        kv_match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)\s*$", line)
        if kv_match:
            key = kv_match.group(1)
            value = kv_match.group(2)
            current_key = key

            if value == "":
                fm.setdefault(key, [])
                continue

            # strip surrounding quotes
            if (value.startswith('"') and value.endswith('"')) or \
               (value.startswith("'") and value.endswith("'")):
                value = value[1:-1]
            fm[key] = value
            continue

        raise ValueError(f'Unsupported frontmatter line: "{line}"')

    return fm


def validate_skill_frontmatter(skill_name, fm):
    for k in ("name", "description", "author", "version"):
        v = fm.get(k)
        if not isinstance(v, str) or not v.strip():
            fail(f'{skill_name}: frontmatter "{k}" must be a non-empty string')

    tags = fm.get("tags")
    if not isinstance(tags, list) or len(tags) == 0 or \
       any(not isinstance(t, str) or not t.strip() for t in tags):
        fail(f'{skill_name}: frontmatter "tags" must be a non-empty list of strings')


def walk_dir(directory, relative_base):
    files = []
    try:
        entries = sorted(os.listdir(directory))
    except OSError as e:
        fail(f"{relative_base}: cannot list directory: {e}")
        return files

    for name in entries:
        rel = os.path.join(relative_base, name)
        abs_path = safe_join(REPO_ROOT, rel)

        if os.path.islink(abs_path):
            fail(f"{relative_base}: symlink not allowed: {rel}")
        elif os.path.isdir(abs_path):
            files.extend(walk_dir(abs_path, rel))
        elif os.path.isfile(abs_path):
            files.append((abs_path, rel))
        else:
            fail(f"{relative_base}: unsupported file type: {rel}")

    return files


def main():
    global had_failure

    try:
        root_entries = sorted(os.listdir(SKILLS_ROOT))
    except OSError as e:
        fail(f"Cannot list skills root: {e}")
        sys.exit(1)

    skill_dirs = [
        name for name in root_entries
        if os.path.isdir(os.path.join(SKILLS_ROOT, name))
        and name not in IGNORE_DIRS_AT_ROOT
        and not name.startswith(".")
    ]

    if not skill_dirs:
        fail("No skill directories found at repo root.")
        sys.exit(1)

    ok(f"Found {len(skill_dirs)} skill directories.")

    for skill_name in skill_dirs:
        skill_path = os.path.join(SKILLS_ROOT, skill_name)
        skill_md = os.path.join(skill_path, "SKILL.md")

        if not os.path.exists(skill_md):
            fail(f"{skill_name}: missing SKILL.md")
            continue

        try:
            with open(skill_md, "r", encoding="utf-8") as f:
                content = f.read()
            fm = parse_frontmatter(content)
            if fm is None:
                fail(f"{skill_name}: SKILL.md must start with YAML frontmatter (---)")
            else:
                validate_skill_frontmatter(skill_name, fm)
        except Exception as e:
            fail(f"{skill_name}: invalid frontmatter: {e}")

        files = walk_dir(skill_path, skill_name)

        if len(files) > MAX_FILES_PER_SKILL:
            fail(f"{skill_name}: too many files ({len(files)}). Limit {MAX_FILES_PER_SKILL}")

        for abs_path, rel in files:
            if os.path.islink(abs_path):
                fail(f"{skill_name}: symlink not allowed: {rel}")
                continue

            base = os.path.basename(rel)
            _, ext = os.path.splitext(rel)
            ext = ext.lower()

            if base in DENY_FILENAMES:
                fail(f"{skill_name}: denylisted filename: {rel}")
            if ext in DENY_EXTENSIONS:
                fail(f'{skill_name}: denylisted extension "{ext}": {rel}')

            is_allowed_by_name = base in ALLOW_FILENAMES
            if not is_allowed_by_name:
                if ext:
                    if ext not in ALLOW_EXTENSIONS and base != "SKILL.md":
                        fail(f'{skill_name}: extension "{ext}" not allowed: {rel}')
                else:
                    fail(f"{skill_name}: file without extension not allowed: {rel}")

            try:
                st = os.stat(abs_path)
            except OSError as e:
                fail(f"{skill_name}: could not stat file: {rel} ({e})")
                continue

            if st.st_size > MAX_FILE_BYTES:
                fail(f"{skill_name}: file too large ({st.st_size} bytes): {rel}")

            # Binary masquerading detection
            is_text_allowed = (
                base == "SKILL.md"
                or is_allowed_by_name
                or (ext and ext in ALLOW_EXTENSIONS)
            )

            if is_text_allowed:
                try:
                    buf = read_file_sample(abs_path, st.st_size)
                    if buf:
                        magic = detect_magic(buf)
                        if magic:
                            fail(f"{skill_name}: binary masquerading detected ({magic}) in text file: {rel}")

                        nul_found, printable_ratio, replacement_ratio = analyze_textlikeness(buf)

                        if nul_found:
                            fail(f"{skill_name}: NUL byte found (binary content) in: {rel}")

                        if printable_ratio < MIN_PRINTABLE_RATIO:
                            fail(f"{skill_name}: low printable ratio ({printable_ratio:.2f}) in text file: {rel}")

                        if replacement_ratio > UTF8_REPLACEMENT_WARN_RATIO:
                            print(
                                f"\u26a0\ufe0f {skill_name}: suspicious encoding "
                                f"(UTF-8 replacement ratio {replacement_ratio * 100:.2f}%) in: {rel}",
                                file=sys.stderr,
                            )
                except Exception as e:
                    fail(f"{skill_name}: could not sample file for binary masquerading checks: {rel} ({e})")

        if not had_failure:
            ok(f"{skill_name}: structure validated")

    if had_failure:
        print("\nStructure validation FAILED.", file=sys.stderr)
        sys.exit(1)

    print("\nStructure validation PASSED.")
    sys.exit(0)


if __name__ == "__main__":
    main()
