"""robots.txt parsing following RFC 9309 (longest match wins, allow wins ties)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# (user-agent token, operator, purpose) -- purpose: "search" = needed to appear/cite in search or AI answers,
# "training" = model training only (blocking is a business choice), "seo-tool" = third-party SEO crawlers.
KNOWN_BOTS: List[Tuple[str, str, str]] = [
    ("Googlebot", "Google", "search"),
    ("Bingbot", "Microsoft Bing / Copilot", "search"),
    ("OAI-SearchBot", "OpenAI ChatGPT search", "ai-search"),
    ("ChatGPT-User", "OpenAI ChatGPT browsing", "ai-search"),
    ("Claude-SearchBot", "Anthropic Claude search", "ai-search"),
    ("Claude-User", "Anthropic Claude browsing", "ai-search"),
    ("PerplexityBot", "Perplexity", "ai-search"),
    ("Perplexity-User", "Perplexity browsing", "ai-search"),
    ("DuckAssistBot", "DuckDuckGo AI answers", "ai-search"),
    ("Applebot", "Apple Siri / Spotlight", "ai-search"),
    ("GPTBot", "OpenAI model training", "training"),
    ("ClaudeBot", "Anthropic model training", "training"),
    ("Google-Extended", "Google Gemini training", "training"),
    ("Applebot-Extended", "Apple AI training", "training"),
    ("CCBot", "Common Crawl", "training"),
    ("meta-externalagent", "Meta AI", "training"),
    ("AhrefsBot", "Ahrefs", "seo-tool"),
    ("SemrushBot", "Semrush", "seo-tool"),
]


@dataclass
class Group:
    agents: List[str] = field(default_factory=list)
    rules: List[Tuple[bool, str]] = field(default_factory=list)  # (allow?, path pattern)


@dataclass
class Robots:
    groups: List[Group] = field(default_factory=list)
    sitemaps: List[str] = field(default_factory=list)

    def rules_for(self, agent: str) -> Tuple[Optional[List[Tuple[bool, str]]], bool]:
        """Return (rules, explicit) for a user-agent token. explicit=True if the bot is named."""
        token = agent.lower()
        named = [g for g in self.groups if token in g.agents]
        if named:
            return [r for g in named for r in g.rules], True
        star = [g for g in self.groups if "*" in g.agents]
        if star:
            return [r for g in star for r in g.rules], False
        return None, False

    def is_allowed(self, agent: str, path: str = "/") -> Tuple[bool, bool]:
        rules, explicit = self.rules_for(agent)
        if not rules:
            return True, explicit
        return path_allowed(rules, path), explicit


def _pattern_to_regex(pattern: str) -> "re.Pattern[str]":
    anchored = pattern.endswith("$")
    if anchored:
        pattern = pattern[:-1]
    regex = "".join(".*" if ch == "*" else re.escape(ch) for ch in pattern)
    return re.compile("^" + regex + ("$" if anchored else ""))


def path_allowed(rules: List[Tuple[bool, str]], path: str) -> bool:
    best_len = -1
    best_allow = True
    for allow, pattern in rules:
        if pattern == "":
            continue  # "Disallow:" with empty value means allow everything
        if _pattern_to_regex(pattern).match(path):
            length = len(pattern)
            if length > best_len or (length == best_len and allow):
                best_len = length
                best_allow = allow
    return best_allow


def parse_robots(text: str) -> Robots:
    robots = Robots()
    current: Optional[Group] = None
    last_was_agent = False
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if key == "user-agent":
            if current is None or not last_was_agent:
                current = Group()
                robots.groups.append(current)
            current.agents.append(value.lower())
            last_was_agent = True
            continue
        if key in ("allow", "disallow"):
            if current is not None:
                current.rules.append((key == "allow", value))
            last_was_agent = False
        elif key == "sitemap":
            if value:
                robots.sitemaps.append(value)
        else:
            last_was_agent = False
    return robots


def bot_access(robots: Optional[Robots], path: str = "/") -> List[Dict[str, object]]:
    rows = []
    for token, operator, purpose in KNOWN_BOTS:
        if robots is None:
            allowed, explicit = True, False
        else:
            allowed, explicit = robots.is_allowed(token, path)
        rows.append({"bot": token, "operator": operator, "purpose": purpose,
                     "allowed": allowed, "explicit": explicit})
    return rows
