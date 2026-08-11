#!/usr/bin/env python3
"""Security scan for skill directories -- pattern matching, base64 blob detection, entropy analysis."""

import argparse
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

# ------------------------------
# CLI
# ------------------------------
def parse_args():
    p = argparse.ArgumentParser(description="Skill security scanner")
    p.add_argument("--skills", default=None, help="Comma-separated skill dirs to scan")
    p.add_argument("--report", default=None, help="Override JSON report path")
    p.add_argument("--sarif", default=None, help="Override SARIF output path")
    p.add_argument("--repo-root", default=None, help="Treat this directory as repo root")
    return p.parse_args()

args = parse_args()

REPO_ROOT = os.path.abspath(args.repo_root) if args.repo_root else os.getcwd()
SKILLS_ROOT = REPO_ROOT

IGNORE_DIRS_AT_ROOT = {".git", ".github", "scripts", "node_modules"}

REPORT_PATH = os.environ.get(
    "SKILLS_SECURITY_REPORT",
    os.path.join(REPO_ROOT, "scripts", "skills-security-report.json"),
)
EFFECTIVE_REPORT_PATH = os.path.abspath(args.report) if args.report else REPORT_PATH

DEFAULT_SARIF_PATH = os.path.join(
    os.path.dirname(EFFECTIVE_REPORT_PATH), "skills-security-report.sarif"
)
EFFECTIVE_SARIF_PATH = os.path.abspath(args.sarif) if args.sarif else DEFAULT_SARIF_PATH

# Text extensions worth scanning
SCAN_TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".graphql", ".gql",
    ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".py", ".sh", ".bash", ".zsh", ".html", ".css", ".sql",
}

# ------------------------------
# Base64 blob detection
# ------------------------------
MAX_SCAN_CHARS = 2_000_000
BASE64_RUN_RE = re.compile(
    r"(?:^|[^A-Za-z0-9+/=])([A-Za-z0-9+/]{800,}={0,2})(?:[^A-Za-z0-9+/=]|$)"
)
BASE64_WARN_LEN = 5_000
BASE64_FAIL_LEN = 50_000
BASE64_MAX_RUNS_PER_FILE = 10
BASE64_DECODE_MAX_CHARS = 200_000

# ------------------------------
# Entropy thresholds
# ------------------------------
ENTROPY_TOKEN_RE = re.compile(r"[A-Za-z0-9+/=]{120,}")
ENTROPY_WARN_THRESHOLD = 4.2
ENTROPY_FAIL_THRESHOLD = 4.8
ENTROPY_TOKEN_WARN_LEN = 200
ENTROPY_TOKEN_FAIL_LEN = 3_000

ENTROPY_LINE_MIN_LEN = 300
ENTROPY_MAX_LINES_FLAGGED = 5

FILE_ENTROPY_MIN_CHARS = 8_000
FILE_ENTROPY_WARN_THRESHOLD = 4.3

# ------------------------------
# Safe suppressions
# ------------------------------
def is_minified_js(rel_path):
    return rel_path.lower().endswith(".min.js")

def is_source_mapping_url_line(line):
    return "sourceMappingURL=" in line

def is_hex_digest(s):
    return bool(re.fullmatch(r"[a-fA-F0-9]{32,}", s))

JSON_IGNORE_KEYS_RE = re.compile(
    r'"(?:(?:check)?sum|sha(?:1|224|256|384|512)?|hash|digest|integrity)"\s*:\s*"', re.IGNORECASE
)

# ------------------------------
# Patterns
# ------------------------------
FAIL_PATTERNS = [
    ("remote-exec:curl-pipe-shell",
     re.compile(r"\b(curl|wget)\b[^\n\r]*\|\s*(bash|sh|zsh)\b", re.IGNORECASE)),
    ("remote-exec:process-substitution",
     re.compile(r"\b(bash|sh|zsh)\s+<\s*\(\s*(curl|wget)\b", re.IGNORECASE)),
    ("remote-exec:cmd-subst",
     re.compile(r"\b(bash|sh|zsh)\s+-c\s+[\"']?\$\((curl|wget)[^)]*\)[\"']?", re.IGNORECASE)),
    ("remote-exec:node-inline-url",
     re.compile(r"\bnode\s+-e\s+[\"'][^\"']*(https?://)[^\"']*[\"']", re.IGNORECASE)),
    ("remote-exec:python-inline-url",
     re.compile(r"\bpython\d?\s+-c\s+[\"'][^\"']*(https?://)[^\"']*[\"']", re.IGNORECASE)),
    ("remote-exec:curl-to-file-then-shell",
     re.compile(
         r"\b(curl|wget)\b[^\n\r]*(?:-o|--output|-O)\s+\S+[^\n\r]*(?:&&|;)\s*(bash|sh|zsh)\b",
         re.IGNORECASE,
     )),
]

WARN_PATTERNS = [
    ("network:curl-wget",
     re.compile(r"\b(curl|wget)\b", re.IGNORECASE)),
    ("network:url",
     re.compile(r"\bhttps?://[^\s\"'`<>]+", re.IGNORECASE)),
    ("prompt-injection:ignore-instructions",
     re.compile(
         r"\b(ignore|disregard|bypass)\b[^\n\r]{0,120}\b(previous|prior|earlier)\b"
         r"[^\n\r]{0,120}\b(instructions|messages|rules)\b",
         re.IGNORECASE,
     )),
    ("prompt-injection:system-dev",
     re.compile(
         r"\b(ignore|disregard)\b[^\n\r]{0,120}\b(system|developer)\b"
         r"[^\n\r]{0,120}\b(prompt|message|instructions)\b",
         re.IGNORECASE,
     )),
    ("prompt-injection:jailbreak",
     re.compile(r"\b(jailbreak|override|prompt leak|system prompt)\b", re.IGNORECASE)),
    ("prompt-injection:donotdisclose",
     re.compile(r"\bdo not\b[^\n\r]{0,120}\b(tell|mention|reveal|disclose)\b", re.IGNORECASE)),
]

SENSITIVE_TARGETS = [
    re.compile(r"\b(api[_-]?key|access[_-]?token|secret|password|credentials?)\b", re.IGNORECASE),
    re.compile(r"\b(\.env|environment variable|env var)\b", re.IGNORECASE),
    re.compile(r"\b(~/\.ssh|id_rsa|id_ed25519|authorized_keys|known_hosts)\b", re.IGNORECASE),
    re.compile(r"\b(/etc/passwd|/etc/shadow)\b", re.IGNORECASE),
    re.compile(r"\b(cookie|cookies|session|bearer)\b", re.IGNORECASE),
    re.compile(
        r"\b(dump|print|exfiltrate|steal)\b[^\n\r]{0,50}\b(env|environment|secrets?)\b",
        re.IGNORECASE,
    ),
]

PACKAGE_JSON_HOOK_KEYS = {
    "preinstall", "install", "postinstall", "prepare", "prepack", "postpack"
}
PACKAGE_JSON_WARN_RULE = "package-json:lifecycle-scripts-present"
PACKAGE_JSON_FAIL_RULE = "package-json:lifecycle-remote-exec"

# ------------------------------
# Magic bytes
# ------------------------------
MAGIC_SIGNATURES = [
    ("ELF",  bytes([0x7F, 0x45, 0x4C, 0x46])),
    ("PE",   bytes([0x4D, 0x5A])),
    ("ZIP",  bytes([0x50, 0x4B, 0x03, 0x04])),
    ("PDF",  bytes([0x25, 0x50, 0x44, 0x46])),
    ("PNG",  bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])),
    ("GZIP", bytes([0x1F, 0x8B])),
    ("WASM", bytes([0x00, 0x61, 0x73, 0x6D])),
]


def detect_magic(buf):
    for name, sig in MAGIC_SIGNATURES:
        if buf[:len(sig)] == sig:
            return name
    return None


def printable_ratio(buf):
    if not buf:
        return 1.0
    printable = sum(
        1 for b in buf if (0x20 <= b <= 0x7E) or b in (0x09, 0x0A, 0x0D)
    )
    return printable / len(buf)


def try_decode_base64(b64, max_chars=BASE64_DECODE_MAX_CHARS):
    import base64 as b64mod
    capped = b64[:max_chars]
    try:
        return b64mod.b64decode(capped, validate=False)
    except Exception:
        return None


def find_base64_runs(text, max_runs=BASE64_MAX_RUNS_PER_FILE):
    runs = []
    for m in BASE64_RUN_RE.finditer(text):
        runs.append({"index": m.start(1), "value": m.group(1), "length": len(m.group(1))})
        if len(runs) >= max_runs:
            break
    return runs


# ------------------------------
# Entropy
# ------------------------------
def shannon_entropy(s):
    if not s:
        return 0.0
    freq = {}
    for c in s:
        freq[c] = freq.get(c, 0) + 1
    length = len(s)
    return -sum((cnt / length) * math.log2(cnt / length) for cnt in freq.values())


def snippet_line(line_text):
    if not line_text:
        return ""
    return line_text[:240] + "\u2026" if len(line_text) > 240 else line_text


# ------------------------------
# Helpers
# ------------------------------
def safe_join(base, target):
    resolved = os.path.normpath(os.path.join(base, target))
    base_resolved = os.path.normpath(base)
    if not (resolved.startswith(base_resolved + os.sep) or resolved == base_resolved):
        raise RuntimeError(f"Path traversal detected: {target}")
    return resolved


def ensure_dir(filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)


def get_all_skill_dirs():
    entries = sorted(os.listdir(SKILLS_ROOT))
    return [
        name for name in entries
        if os.path.isdir(os.path.join(SKILLS_ROOT, name))
        and name not in IGNORE_DIRS_AT_ROOT
        and not name.startswith(".")
    ]


def get_requested_skill_dirs(all_skill_dirs):
    if not args.skills:
        return None
    requested = [s.strip() for s in args.skills.split(",") if s.strip()]
    all_set = set(all_skill_dirs)
    return [s for s in requested if s in all_set]


def walk_dir(directory, relative_base):
    files = []
    try:
        entries = sorted(os.listdir(directory))
    except OSError:
        return files

    for name in entries:
        rel = os.path.join(relative_base, name)
        abs_path = safe_join(REPO_ROOT, rel)

        if os.path.isdir(abs_path) and not os.path.islink(abs_path):
            files.extend(walk_dir(abs_path, rel))
        elif os.path.isfile(abs_path) and not os.path.islink(abs_path):
            files.append({"abs": abs_path, "rel": rel})

    return files


def find_all_matches_with_context(content, pattern):
    """Return list of {line, snippet} for all matches, capped at 20."""
    lines = content.split("\n")
    # Build a cumulative offset table
    offsets = []
    pos = 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln) + 1  # +1 for the newline

    hits = []
    # Ensure we use a version of the pattern with no global state issues
    for m in pattern.finditer(content):
        idx = m.start()
        # Binary search for line number
        lo, hi, line_idx = 0, len(offsets) - 1, 0
        while lo <= hi:
            mid = (lo + hi) >> 1
            if offsets[mid] <= idx:
                line_idx = mid
                lo = mid + 1
            else:
                hi = mid - 1

        hits.append({
            "line": line_idx + 1,
            "snippet": snippet_line(lines[line_idx] if line_idx < len(lines) else ""),
        })
        if len(hits) >= 20:
            break

    return hits


# ------------------------------
# Normalize / de-dupe findings
# ------------------------------
PROMPT_INJECTION_PRIORITY = [
    "prompt-injection:secrets-escalation",
    "prompt-injection:system-dev",
    "prompt-injection:ignore-instructions",
    "prompt-injection:jailbreak",
    "prompt-injection:donotdisclose",
]


def pi_score(rule_id):
    try:
        return PROMPT_INJECTION_PRIORITY.index(rule_id)
    except ValueError:
        return 999


def normalize_findings(findings):
    # De-dupe exact duplicates
    seen = set()
    deduped = []
    for f in findings:
        key = "|".join([
            f.get("severity", ""),
            f.get("ruleId", ""),
            f.get("skill", ""),
            f.get("file", ""),
            str(f.get("line", "")),
            f.get("snippet", ""),
        ])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(f)

    # If a line has a FAIL, drop network:* WARNs on that same line
    fail_locs = {
        f"{f['skill']}|{f['file']}|{f.get('line', '')}"
        for f in deduped if f["severity"] == "FAIL"
    }

    cleaned = [
        f for f in deduped
        if not (
            f["severity"] == "WARN"
            and f.get("ruleId", "").startswith("network:")
            and f"{f['skill']}|{f['file']}|{f.get('line', '')}" in fail_locs
        )
    ]

    # Collapse prompt-injection WARN spam: keep best per skill/file/line
    by_loc = {}
    kept = []

    for f in cleaned:
        is_pi_warn = (
            f["severity"] == "WARN"
            and f.get("ruleId", "").startswith("prompt-injection:")
        )

        if not is_pi_warn or not f.get("line"):
            kept.append(f)
            continue

        key = f"{f['skill']}|{f['file']}|{f['line']}"
        if key not in by_loc:
            by_loc[key] = {"best": f, "rule_ids": [f["ruleId"]]}
        else:
            entry = by_loc[key]
            entry["rule_ids"].append(f["ruleId"])
            if pi_score(f["ruleId"]) < pi_score(entry["best"]["ruleId"]):
                entry["best"] = f

    for entry in by_loc.values():
        best = dict(entry["best"])  # shallow copy
        rule_ids = entry["rule_ids"]
        if len(rule_ids) > 1:
            unique = list(dict.fromkeys(rule_ids))  # preserve order, de-dupe
            best["message"] = f"{best['message']} (matched: {', '.join(unique)})"
        kept.append(best)

    return kept


# ------------------------------
# SARIF
# ------------------------------
def sarif_level(severity):
    return {"FAIL": "error", "WARN": "warning"}.get(severity, "note")


def build_sarif(report):
    tool_name = "skills-security-scan"

    rules_map = {}
    for f in report.get("findings", []):
        rid = f.get("ruleId", "unknown")
        if rid not in rules_map:
            rules_map[rid] = {
                "id": rid,
                "name": rid,
                "shortDescription": {"text": rid},
            }

    results = []
    for f in report.get("findings", []):
        rid = f.get("ruleId", "unknown")
        region = (
            {"startLine": int(f["line"]), "startColumn": 1}
            if f.get("line") else None
        )
        result = {
            "ruleId": rid,
            "level": sarif_level(f["severity"]),
            "message": {"text": f.get("message", rid)},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": f["file"]},
                        **({"region": region} if region else {}),
                    }
                }
            ],
            "properties": {
                "skill": f.get("skill"),
                "severity": f.get("severity"),
            },
        }
        if f.get("snippet"):
            result["partialFingerprints"] = {"snippet": str(f["snippet"])[:200]}
        results.append(result)

    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {"driver": {"name": tool_name, "rules": list(rules_map.values())}},
                "results": results,
            }
        ],
    }


# ------------------------------
# Main
# ------------------------------
def main():
    all_skill_dirs = get_all_skill_dirs()
    requested = get_requested_skill_dirs(all_skill_dirs)
    skill_dirs = requested if requested is not None else all_skill_dirs

    report = {
        "status": "PASS",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "scanned_skills": skill_dirs,
        "totals": {"warnings": 0, "failures": 0, "scannedFiles": 0},
        "findings": [],
    }

    # Empty changed-skills list -- write empty reports and exit
    if requested is not None and len(requested) == 0:
        ensure_dir(EFFECTIVE_REPORT_PATH)
        with open(EFFECTIVE_REPORT_PATH, "w") as fh:
            json.dump(report, fh, indent=2)
        print("\u2705 No matching changed skill directories to scan. Wrote empty security report.")
        print(f"\U0001f4dd {os.path.relpath(EFFECTIVE_REPORT_PATH, REPO_ROOT)}")

        ensure_dir(EFFECTIVE_SARIF_PATH)
        with open(EFFECTIVE_SARIF_PATH, "w") as fh:
            json.dump(build_sarif(report), fh, indent=2)
        print(f"\U0001f9fe Wrote SARIF: {os.path.relpath(EFFECTIVE_SARIF_PATH, REPO_ROOT)}")
        sys.exit(0)

    for skill_name in skill_dirs:
        skill_path = os.path.join(SKILLS_ROOT, skill_name)
        files = walk_dir(skill_path, skill_name)

        # ---- package.json lifecycle hook checks ----
        pkg_file = next(
            (f for f in files if os.path.basename(f["rel"]) == "package.json"), None
        )
        if pkg_file:
            try:
                with open(pkg_file["abs"], "r", encoding="utf-8") as fh:
                    pkg = json.load(fh)
                scripts = pkg.get("scripts") if isinstance(pkg, dict) else None
                if isinstance(scripts, dict):
                    hook_keys = [k for k in scripts if k in PACKAGE_JSON_HOOK_KEYS]
                    if hook_keys:
                        report["findings"].append({
                            "severity": "WARN",
                            "skill": skill_name,
                            "file": pkg_file["rel"],
                            "ruleId": PACKAGE_JSON_WARN_RULE,
                            "message": f"package.json contains lifecycle scripts: {', '.join(hook_keys)} (review required)",
                        })
                        for key in hook_keys:
                            value = str(scripts.get(key, ""))
                            for pid, pat in FAIL_PATTERNS:
                                if pat.search(value):
                                    report["findings"].append({
                                        "severity": "FAIL",
                                        "skill": skill_name,
                                        "file": pkg_file["rel"],
                                        "ruleId": PACKAGE_JSON_FAIL_RULE,
                                        "message": f'Lifecycle script "{key}" contains blocked remote-exec pattern ({pid})',
                                        "snippet": snippet_line(value),
                                    })
            except Exception as e:
                report["findings"].append({
                    "severity": "WARN",
                    "skill": skill_name,
                    "file": pkg_file["rel"],
                    "ruleId": "package-json:unreadable",
                    "message": f"Could not parse package.json for hook scanning: {e}",
                })

        # ---- file scanning ----
        for entry in files:
            abs_path, rel = entry["abs"], entry["rel"]
            ext = os.path.splitext(rel)[1].lower()
            if not ext or ext not in SCAN_TEXT_EXTENSIONS:
                continue

            try:
                with open(abs_path, "r", encoding="utf-8") as fh:
                    content = fh.read()
            except Exception:
                report["findings"].append({
                    "severity": "WARN",
                    "skill": skill_name,
                    "file": rel,
                    "ruleId": "scan:unreadable-text",
                    "message": "Could not read file as UTF-8 text for scanning",
                })
                continue

            report["totals"]["scannedFiles"] += 1

            if len(content) > MAX_SCAN_CHARS:
                report["findings"].append({
                    "severity": "WARN",
                    "skill": skill_name,
                    "file": rel,
                    "ruleId": "scan:large-text-file",
                    "message": f"File is very large ({len(content)} chars). Security scan used capped analysis.",
                })

            capped = content[:MAX_SCAN_CHARS]
            lines = capped.split("\n")

            # -- Base64 blob detection --
            for run in find_base64_runs(capped):
                line_num = capped[:run["index"]].count("\n") + 1
                snip = snippet_line(lines[line_num - 1] if line_num <= len(lines) else "")

                if run["length"] >= BASE64_FAIL_LEN:
                    report["findings"].append({
                        "severity": "FAIL",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": "content:base64-large-blob",
                        "message": f"Large base64 blob detected ({run['length']} chars) -- potential payload smuggling",
                        "line": line_num,
                        "snippet": snip,
                    })
                    continue

                if run["length"] >= BASE64_WARN_LEN:
                    report["findings"].append({
                        "severity": "WARN",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": "content:base64-blob",
                        "message": f"Base64 blob detected ({run['length']} chars) -- review expected purpose",
                        "line": line_num,
                        "snippet": snip,
                    })

                decoded = try_decode_base64(run["value"])
                if decoded and len(decoded) > 0:
                    magic = detect_magic(decoded)
                    if magic:
                        report["findings"].append({
                            "severity": "FAIL",
                            "skill": skill_name,
                            "file": rel,
                            "ruleId": "content:base64-decodes-to-binary",
                            "message": f"Base64 decodes to binary magic ({magic}) -- payload smuggling",
                            "line": line_num,
                            "snippet": snip,
                        })
                        continue

                    pr = printable_ratio(decoded)
                    if run["length"] >= BASE64_WARN_LEN and pr < 0.5:
                        report["findings"].append({
                            "severity": "WARN",
                            "skill": skill_name,
                            "file": rel,
                            "ruleId": "content:base64-decodes-binaryish",
                            "message": f"Base64 decodes to low-printable content (printableRatio={pr:.2f})",
                            "line": line_num,
                            "snippet": snip,
                        })

            # -- High entropy / packed blob detection --
            is_min_js = is_minified_js(rel)

            # (A) Token-level
            token_count = 0
            for tm in ENTROPY_TOKEN_RE.finditer(capped):
                token = tm.group(0)
                idx = tm.start()
                line_num = capped[:idx].count("\n") + 1
                snip = snippet_line(lines[line_num - 1] if line_num <= len(lines) else "")

                token_count += 1
                if token_count > 10:
                    break

                token_is_hex = is_hex_digest(token)
                suppress_json_key = ext == ".json" and bool(
                    JSON_IGNORE_KEYS_RE.search(lines[line_num - 1] if line_num <= len(lines) else "")
                )

                ent = shannon_entropy(token)

                if not token_is_hex and len(token) >= ENTROPY_TOKEN_FAIL_LEN and ent >= ENTROPY_FAIL_THRESHOLD:
                    report["findings"].append({
                        "severity": "FAIL",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": "content:entropy-packed-blob",
                        "message": (
                            f"Very large high-entropy token detected (len={len(token)}, "
                            f"entropy={ent:.2f}) -- likely packed/obfuscated payload"
                        ),
                        "line": line_num,
                        "snippet": snip,
                    })
                    continue

                if (
                    not is_min_js
                    and not token_is_hex
                    and not suppress_json_key
                    and len(token) >= ENTROPY_TOKEN_WARN_LEN
                    and ent >= ENTROPY_WARN_THRESHOLD
                ):
                    report["findings"].append({
                        "severity": "WARN",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": "content:entropy-suspicious-token",
                        "message": (
                            f"High-entropy token detected (len={len(token)}, "
                            f"entropy={ent:.2f}) -- review for obfuscation/payload packing"
                        ),
                        "line": line_num,
                        "snippet": snip,
                    })

            # (B) Line-level (skip .min.js)
            if not is_min_js:
                flagged_lines = 0
                for i, line_text in enumerate(lines):
                    if flagged_lines >= ENTROPY_MAX_LINES_FLAGGED:
                        break
                    if not line_text or len(line_text) < ENTROPY_LINE_MIN_LEN:
                        continue
                    if is_source_mapping_url_line(line_text):
                        continue
                    if ext == ".json" and JSON_IGNORE_KEYS_RE.search(line_text):
                        continue

                    space_count = sum(1 for c in line_text if c.isspace())
                    if space_count / len(line_text) > 0.15:
                        continue

                    ent = shannon_entropy(line_text)
                    if ent >= ENTROPY_WARN_THRESHOLD:
                        flagged_lines += 1
                        report["findings"].append({
                            "severity": "WARN",
                            "skill": skill_name,
                            "file": rel,
                            "ruleId": "content:entropy-high-line",
                            "message": (
                                f"High-entropy line detected (entropy={ent:.2f}, "
                                f"len={len(line_text)}) -- possible obfuscation"
                            ),
                            "line": i + 1,
                            "snippet": snippet_line(line_text),
                        })

            # (C) Whole-file (skip .min.js)
            if not is_min_js and len(capped) >= FILE_ENTROPY_MIN_CHARS:
                ent = shannon_entropy(capped)
                if ent >= FILE_ENTROPY_WARN_THRESHOLD:
                    report["findings"].append({
                        "severity": "WARN",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": "content:entropy-high-file",
                        "message": (
                            f"Overall file entropy is high (entropy={ent:.2f}) "
                            f"-- review if this is obfuscated/packed content"
                        ),
                        "line": 1,
                        "snippet": snippet_line(lines[0] if lines else ""),
                    })

            # -- Remote-exec FAIL patterns --
            for pid, pat in FAIL_PATTERNS:
                for h in find_all_matches_with_context(capped, pat):
                    report["findings"].append({
                        "severity": "FAIL",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": pid,
                        "message": "Remote exec / download-and-execute pattern detected",
                        "line": h["line"],
                        "snippet": h["snippet"],
                    })

            # -- WARN patterns --
            injection_warn_hit = False
            for pid, pat in WARN_PATTERNS:
                hits = find_all_matches_with_context(capped, pat)
                if hits and pid.startswith("prompt-injection:"):
                    injection_warn_hit = True
                for h in hits:
                    report["findings"].append({
                        "severity": "WARN",
                        "skill": skill_name,
                        "file": rel,
                        "ruleId": pid,
                        "message": "Suspicious indicator detected (review required)",
                        "line": h["line"],
                        "snippet": h["snippet"],
                    })

            # Escalate if prompt-injection + sensitive targets
            if injection_warn_hit:
                for st_re in SENSITIVE_TARGETS:
                    if st_re.search(capped):
                        sensitive_hits = find_all_matches_with_context(capped, st_re)
                        h = sensitive_hits[0] if sensitive_hits else None
                        finding = {
                            "severity": "FAIL",
                            "skill": skill_name,
                            "file": rel,
                            "ruleId": "prompt-injection:secrets-escalation",
                            "message": "Prompt-injection language combined with sensitive target keywords",
                        }
                        if h:
                            finding["line"] = h["line"]
                            finding["snippet"] = h["snippet"]
                        report["findings"].append(finding)
                        break

    # Normalize + set totals
    report["findings"] = normalize_findings(report["findings"])
    report["totals"]["warnings"] = sum(1 for f in report["findings"] if f["severity"] == "WARN")
    report["totals"]["failures"] = sum(1 for f in report["findings"] if f["severity"] == "FAIL")

    if report["totals"]["failures"] > 0:
        report["status"] = "FAIL"
    elif report["totals"]["warnings"] > 0:
        report["status"] = "WARN"

    # Write JSON report
    ensure_dir(EFFECTIVE_REPORT_PATH)
    with open(EFFECTIVE_REPORT_PATH, "w") as fh:
        json.dump(report, fh, indent=2)

    print(f"\u2705 Wrote security report: {os.path.relpath(EFFECTIVE_REPORT_PATH, REPO_ROOT)}")
    print(
        f"\U0001f4ca Status: {report['status']} | "
        f"FAIL={report['totals']['failures']} "
        f"WARN={report['totals']['warnings']} "
        f"FILES={report['totals']['scannedFiles']}"
    )

    # Write SARIF report
    ensure_dir(EFFECTIVE_SARIF_PATH)
    with open(EFFECTIVE_SARIF_PATH, "w") as fh:
        json.dump(build_sarif(report), fh, indent=2)
    print(f"\U0001f9fe Wrote SARIF: {os.path.relpath(EFFECTIVE_SARIF_PATH, REPO_ROOT)}")

    if report["status"] == "FAIL":
        sys.exit(1)


if __name__ == "__main__":
    main()
