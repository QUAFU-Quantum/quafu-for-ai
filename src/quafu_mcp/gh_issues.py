"""Host-gated GitHub issue creation via ``gh`` with allowlist, redaction, and deduplication."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from typing import Any

from .redact import redact_text

ALLOWED_REPOS: dict[str, str] = {
    "quafu-sdk": "QUAFU-Quantum/quafu-sdk",
    "quafu-algorithms": "QUAFU-Quantum/quafu-algorithms",
    "quafu-for-ai": "QUAFU-Quantum/quafu-for-ai",
    "QUAFU-Quantum/quafu-sdk": "QUAFU-Quantum/quafu-sdk",
    "QUAFU-Quantum/quafu-algorithms": "QUAFU-Quantum/quafu-algorithms",
    "QUAFU-Quantum/quafu-for-ai": "QUAFU-Quantum/quafu-for-ai",
}

ALLOWED_LABELS = frozenset({"bug", "enhancement", "documentation", "question", "ai-agent", "mcp", "cli", "skill"})


def resolve_repo(repo: str) -> str:
    """Resolve short repo id or owner/name against the strict allowlist."""
    key = (repo or "").strip()
    if key not in ALLOWED_REPOS:
        allowed = sorted(set(ALLOWED_REPOS.values()))
        raise ValueError(f"Repository {repo!r} is not in the allowed list: {', '.join(allowed)}")
    return ALLOWED_REPOS[key]


def build_safe_body(
    *,
    summary: str,
    reproduction: str = "",
    error_text: str = "",
    doctor_summary: str = "",
    job_id: str = "",
    fingerprint: str = "",
) -> str:
    """Construct a secret-scrubbed Markdown issue body from whitelisted fields only."""
    sections: list[str] = ["## Summary", redact_text(summary.strip() or "(no summary provided)")]
    if reproduction and reproduction.strip():
        sections.extend(["", "## Reproduction", redact_text(reproduction.strip())])
    if error_text and error_text.strip():
        sections.extend(["", "## Error Output", "```text", redact_text(error_text.strip()), "```"])
    if job_id and job_id.strip():
        sections.extend(["", "## Job Reference", f"- `job_id`: `{redact_text(job_id.strip())}`"])
    if doctor_summary and doctor_summary.strip():
        sections.extend(["", "## Environment (`quafu doctor`)", "```text", redact_text(doctor_summary.strip()), "```"])
    if fingerprint and fingerprint.strip():
        sections.extend(["", f"<!-- quafu-issue-fingerprint: {redact_text(fingerprint.strip())} -->"])
    return "\n".join(sections).strip() + "\n"


def search_duplicates(
    repo_full: str,
    query: str,
    *,
    limit: int = 5,
    runner=subprocess.run,
) -> list[dict[str, Any]]:
    """Search existing open/closed issues in ``repo_full`` using ``gh issue list``."""
    q = redact_text((query or "").strip())
    if not q:
        return []
    cmd = [
        "gh",
        "issue",
        "list",
        "--repo",
        repo_full,
        "--state",
        "all",
        "--limit",
        str(max(1, min(int(limit), 20))),
        "--search",
        q,
        "--json",
        "number,title,url,state",
    ]
    proc = runner(cmd, capture_output=True, text=True, timeout=20)
    if proc.returncode != 0:
        return []
    try:
        items = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return []
    return items if isinstance(items, list) else []


def create_github_issue(
    *,
    repo: str,
    title: str,
    summary: str,
    reproduction: str = "",
    error_text: str = "",
    doctor_summary: str = "",
    job_id: str = "",
    fingerprint: str = "",
    labels: list[str] | None = None,
    dry_run: bool = False,
    allow_duplicate: bool = False,
    runner=subprocess.run,
) -> dict[str, Any]:
    """Check duplicates, scrub secrets, and file an issue via ``gh issue create``."""
    repo_full = resolve_repo(repo)
    clean_title = redact_text((title or "").strip())
    if not clean_title:
        raise ValueError("Issue title must not be empty.")
    body = build_safe_body(
        summary=summary,
        reproduction=reproduction,
        error_text=error_text,
        doctor_summary=doctor_summary,
        job_id=job_id,
        fingerprint=fingerprint,
    )
    safe_labels = [lbl for lbl in (labels or []) if isinstance(lbl, str) and lbl in ALLOWED_LABELS]

    if runner is subprocess.run and shutil.which("gh") is None:
        raise RuntimeError("GitHub CLI 'gh' is not installed or not on PATH. Install gh and run 'gh auth login'.")

    search_query = fingerprint.strip() or clean_title[:80]
    duplicates = search_duplicates(repo_full, search_query, runner=runner)

    if duplicates and not allow_duplicate and not dry_run:
        return {
            "created": False,
            "reason": "possible_duplicate_found",
            "repo": repo_full,
            "title": clean_title,
            "duplicates": duplicates,
            "hint": "Review existing issues above. Re-run with allow_duplicate=true only if this is a distinct issue.",
        }

    if dry_run:
        return {
            "created": False,
            "dry_run": True,
            "repo": repo_full,
            "title": clean_title,
            "labels": safe_labels,
            "body": body,
            "duplicates": duplicates,
        }

    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False) as tf:
        tf.write(body)
        body_file = tf.name
    try:
        cmd = ["gh", "issue", "create", "--repo", repo_full, "--title", clean_title, "--body-file", body_file]
        for lbl in safe_labels:
            cmd.extend(["--label", lbl])
        proc = runner(cmd, capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            err = redact_text((proc.stderr or proc.stdout or "").strip())
            raise RuntimeError(f"gh issue create failed (exit {proc.returncode}): {err}")
        url = redact_text((proc.stdout or "").strip().splitlines()[-1] if (proc.stdout or "").strip() else "")
        return {
            "created": True,
            "repo": repo_full,
            "title": clean_title,
            "labels": safe_labels,
            "url": url,
            "duplicates_checked": len(duplicates),
        }
    finally:
        try:
            os.unlink(body_file)
        except OSError:
            pass
