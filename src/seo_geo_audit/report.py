"""Render an AuditResult as terminal text, Markdown or JSON."""

from __future__ import annotations

import json
from typing import Dict, List, Tuple

from .audit import CATEGORY_WEIGHT, AuditResult, Issue, Passed
from .messages import CATEGORIES, ISSUES, PASSES, SEVERITIES, t


class _SafeDict(dict):
    def __missing__(self, key):  # leave unknown placeholders visible instead of crashing
        return "{" + key + "}"


def issue_text(issue: Issue, lang: str) -> Tuple[str, str]:
    entry = ISSUES.get(issue.id, {})
    title, fix = entry.get(lang) or entry.get("en") or (issue.id, "")
    params = _SafeDict({k: v for k, v in issue.params.items()})
    return title.format_map(params), fix.format_map(params)


def passed_text(item: Passed, lang: str) -> str:
    entry = PASSES.get(item.id, {})
    text = entry.get(lang) or entry.get("en") or item.id
    return text.format_map(_SafeDict(item.params))


def _affected(issue: Issue) -> str:
    if issue.scope == "page":
        return f"{issue.affected}/{issue.params.get('total', issue.affected)}"
    return ""


def _cat(cat: str, lang: str) -> str:
    return CATEGORIES[cat].get(lang, CATEGORIES[cat]["en"])


def _sev(sev: str, lang: str) -> str:
    return SEVERITIES[sev].get(lang, SEVERITIES[sev]["en"])


def _issue_counts(result: AuditResult) -> Dict[str, int]:
    counts = {c: 0 for c in CATEGORY_WEIGHT}
    for i in result.issues:
        if i.severity != "info":
            counts[i.category] += 1
    return counts


def _footer(lang: str) -> str:
    from . import PROJECT_URL, __version__

    return t("footer", lang, version=__version__, url=PROJECT_URL)


# ------------------------------------------------------------------------------------------------
# JSON
# ------------------------------------------------------------------------------------------------

def render_json(result: AuditResult, lang: str = "en") -> str:
    data = result.to_dict()
    for issue, raw in zip(result.issues, data["issues"]):
        raw["title"], raw["fix"] = issue_text(issue, lang)
    for item, raw in zip(result.passed, data["passed"]):
        raw["text"] = passed_text(item, lang)
    return json.dumps(data, ensure_ascii=False, indent=2)


# ------------------------------------------------------------------------------------------------
# Markdown
# ------------------------------------------------------------------------------------------------

def _md_escape(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown(result: AuditResult, lang: str = "en") -> str:
    out: List[str] = []
    out.append(f"# {t('report_title', lang)}: {result.final_url}")
    out.append("")
    out.append(f"**{t('overall', lang)}: {result.score}/100 ({result.grade})** · "
               f"{t('audited', lang)}: {len(result.pages)} · {t('date', lang)}: {result.date}")
    out.append("")
    out.append(f"| {t('category', lang)} | {t('score', lang)} | {t('issues', lang)} |")
    out.append("|---|---:|---:|")
    counts = _issue_counts(result)
    for cat in CATEGORY_WEIGHT:
        out.append(f"| {_cat(cat, lang)} | {result.scores.get(cat, 0)} | {counts[cat]} |")
    out.append("")

    out.append(f"## {t('issues_found', lang)}")
    out.append("")
    if not result.issues:
        out.append(t("none", lang))
    for n, issue in enumerate(result.issues, 1):
        title, fix = issue_text(issue, lang)
        aff = _affected(issue)
        out.append(f"### {n}. [{_sev(issue.severity, lang)}] {title}")
        meta = f"*{_cat(issue.category, lang)}*"
        if aff:
            meta += f" · {t('affected', lang)}: {aff}"
        out.append(meta)
        out.append("")
        out.append(f"**{t('how_to_fix', lang)}:** {fix}")
        if issue.urls:
            out.append("")
            out.append(f"{t('examples', lang)}:")
            for u in issue.urls:
                out.append(f"- {u}")
        out.append("")

    if result.passed:
        out.append(f"## {t('passed', lang)}")
        out.append("")
        for item in result.passed:
            out.append(f"- ✅ {passed_text(item, lang)}")
        out.append("")

    if result.bots:
        out.append(f"## {t('ai_access', lang)}")
        out.append("")
        out.append(f"| {t('bot', lang)} | {t('operator', lang)} | {t('purpose', lang)} | {t('status', lang)} |")
        out.append("|---|---|---|---|")
        for b in result.bots:
            status = t("allowed", lang) if b["allowed"] else f"**{t('blocked', lang)}**"
            if b["explicit"]:
                status += f" ({t('explicit', lang)})"
            out.append(f"| {b['bot']} | {b['operator']} | {t('purpose_' + str(b['purpose']), lang)} | {status} |")
        out.append("")

    if result.pages:
        out.append(f"## {t('pages', lang)}")
        out.append("")
        out.append(f"| URL | HTTP | {t('title_len', lang)} | H1 | {t('words', lang)} |")
        out.append("|---|---:|---:|---:|---:|")
        for p in result.pages:
            f = p.facts
            status = p.status if not p.error else "ERR"
            title_len = len(f.title) if f and f.title else 0
            h1 = len(f.h1) if f else 0
            words = f.words if f else 0
            out.append(f"| {_md_escape(p.final_url)} | {status} | {title_len} | {h1} | {words} |")
        out.append("")

    out.append(f"_{t('note_sample', lang)}_")
    out.append("")
    out.append(f"_{_footer(lang)}_")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------------
# Terminal
# ------------------------------------------------------------------------------------------------

COLORS = {"critical": "\033[1;31m", "high": "\033[31m", "medium": "\033[33m", "low": "\033[36m",
          "info": "\033[2m", "ok": "\033[32m", "bold": "\033[1m", "reset": "\033[0m"}


def render_text(result: AuditResult, lang: str = "en", color: bool = False) -> str:
    c = COLORS if color else {k: "" for k in COLORS}
    out: List[str] = []
    grade_color = c["ok"] if result.score >= 75 else c["medium"] if result.score >= 50 else c["critical"]
    out.append(f"{c['bold']}{t('report_title', lang)}: {result.final_url}{c['reset']}")
    out.append(f"{t('overall', lang)}: {grade_color}{result.score}/100 ({result.grade}){c['reset']}   "
               f"{t('audited', lang)}: {len(result.pages)}")
    out.append("")
    counts = _issue_counts(result)
    for cat in CATEGORY_WEIGHT:
        score = result.scores.get(cat, 0)
        bar = "█" * (score // 10) + "░" * (10 - score // 10)
        out.append(f"  {bar} {score:>3}  {_cat(cat, lang)} ({counts[cat]})")
    out.append("")
    out.append(f"{c['bold']}{t('issues_found', lang)}{c['reset']}")
    if not result.issues:
        out.append("  " + t("none", lang))
    for issue in result.issues:
        title, fix = issue_text(issue, lang)
        aff = _affected(issue)
        sev = f"{c[issue.severity]}[{_sev(issue.severity, lang)}]{c['reset']}"
        out.append(f"  {sev} {title}" + (f"  ({aff})" if aff else ""))
        out.append(f"      → {fix}")
        for u in issue.urls[:3]:
            out.append(f"        {c['info']}{u}{c['reset']}")
    if result.passed:
        out.append("")
        out.append(f"{c['bold']}{t('passed', lang)}{c['reset']}")
        for item in result.passed:
            out.append(f"  {c['ok']}✓{c['reset']} {passed_text(item, lang)}")
    out.append("")
    out.append(f"{c['info']}{t('note_sample', lang)}{c['reset']}")
    return "\n".join(out) + "\n"
