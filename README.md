# seo-geo-audit

**One command to check whether a website can be found on Google *and* in AI answers (ChatGPT, Claude, Perplexity, Gemini).**
Built for B2B and export websites, where one good inquiry is worth more than a thousand visits.

[中文说明](README.zh-CN.md)

```bash
pipx install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit
seo-geo-audit https://your-site.com
```

```
SEO + GEO audit: https://www.henli-machine.com/
Overall score: 94/100 (A)   Pages audited: 25

  █████████░  96  Crawling & indexing (1)
  ████████░░  86  On-page SEO (5)
  █████████░  92  AI search visibility (GEO) (2)
  ██████████ 100  Structured data (0)
  ██████████ 100  International / multilingual (0)
  █████████░  96  B2B lead generation (1)

Issues to fix (most important first)
  [LOW] Organization schema has no sameAs links
      → Add sameAs links to your LinkedIn, YouTube, Alibaba or other official profiles so AI can identify your brand.
  [LOW] 46 content image(s) have an empty alt attribute (alt="")  (25/25)
      → Empty alt is only right for decorative images. Describe product and project photos ...
```

Full sample reports: [English](examples/henli-machine.com.en.md) · [中文](examples/henli-machine.com.zh.md)

## Why another SEO tool?

Classic SEO crawlers were built before people started asking AI assistants for suppliers. Today a buyer may ask
*"Who makes NC servo feeders for stamping lines?"* and never see a search results page. To be cited in that answer
your site must be **crawlable by AI search bots, readable without JavaScript, and easy to quote**. Most audits do not check
any of that, and almost none look at what matters for an export business: language versions, inquiry paths and spec data.

`seo-geo-audit` checks all three layers in one pass and tells you, in plain English or Chinese, what to fix first.

- **Zero dependencies.** Pure Python standard library, Python 3.9+. Nothing to configure.
- **Polite.** Samples pages from your sitemap (25 by default) with a delay between requests and an honest User-Agent.
- **Readable output.** Terminal, Markdown or JSON; English or Simplified Chinese (`--lang zh`).
- **Agent-ready.** Ships as a [skill](skills/seo-geo-audit/SKILL.md) for Claude Code, Codex and other agents.
- **CI-ready.** `--fail-under 80` makes your pipeline fail when the score drops.

## What it checks

| Area | Checks |
|---|---|
| **Crawling & indexing** | HTTPS and HTTP→HTTPS redirect, www/non-www duplication, redirect chains, server response time, robots.txt present / blocking everything / blocking Googlebot or Bingbot, XML sitemap (index, gzip, RSS/Atom), sitemap URLs that redirect or fail, broken pages, `noindex` (meta and `X-Robots-Tag`), canonical missing or pointing elsewhere |
| **On-page SEO** | Title missing / length / duplicates, meta description missing / length / duplicates, H1 missing or multiple, homepage H1 without keywords, images without alt, content images with empty alt (lazy-load aware), thin content, `<html lang>`, mobile viewport |
| **AI search visibility (GEO)** | Access for 18 crawlers: AI search bots (OAI-SearchBot, ChatGPT-User, Claude-SearchBot, PerplexityBot, …) vs. training bots (GPTBot, ClaudeBot, Google-Extended, CCBot, …) vs. SEO tools; `llms.txt`; JavaScript-only pages; FAQ / Q&A content; `sameAs` entity links |
| **Structured data** | JSON-LD present and valid, Organization / LocalBusiness on the homepage, Product on product pages, BreadcrumbList on inner pages, Open Graph tags |
| **International** | Language folders without hreflang, invalid hreflang codes, missing `x-default`, missing self-reference, non-reciprocal hreflang |
| **B2B lead generation** | Contact / quote page linked from the homepage, inquiry form (incl. HubSpot, Marketo, Typeform… iframes), clickable phone / email / WhatsApp, address & phone in schema, spec tables on product pages |

Every issue comes with a severity (critical → info), the affected pages and a concrete fix.

## Install

Installed straight from GitHub (it is not on PyPI).

```bash
# install once, then use the short command (recommended)
pipx install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit
seo-geo-audit https://example.com

# or with pip
pip install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit

# or run without installing (needs uv: https://docs.astral.sh/uv/)
uvx --from git+https://github.com/henlisongliaoji-cpu/seo-geo-audit seo-geo-audit https://example.com

# update to the latest version
pipx upgrade seo-geo-audit
```

## Usage

```bash
seo-geo-audit example.com                         # terminal report
seo-geo-audit example.com --lang zh               # Chinese report
seo-geo-audit example.com -f md -o report.md      # Markdown file to send to a client or your web agency
seo-geo-audit example.com -f json > report.json   # machine-readable
seo-geo-audit example.com -n 60                   # sample more pages
seo-geo-audit example.com --fail-under 80         # exit code 1 if the score is below 80
```

| Option | Default | Meaning |
|---|---|---|
| `-n, --max-pages` | 25 | Pages sampled from the sitemap (homepage, a contact page and a product page are always included when found) |
| `-f, --format` | text | `text`, `md` or `json` |
| `-l, --lang` | en | `en` or `zh` |
| `-o, --output` | stdout | Write the report to a file |
| `--delay` | 0.3 | Seconds between requests |
| `--timeout` | 15 | Seconds per request |
| `--user-agent` | seo-geo-audit/… | Override the User-Agent |
| `--fail-under` | – | Exit with code 1 below this score |

### In GitHub Actions

```yaml
- name: SEO + GEO audit
  run: |
    pip install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit
    seo-geo-audit https://staging.example.com --fail-under 80 -f md -o audit.md
```

### With Claude Code, Codex and other agents

Copy [`skills/seo-geo-audit`](skills/seo-geo-audit) into your agent's skills folder
(e.g. `~/.claude/skills/` or `.agents/skills/`). Then just ask: *"audit example.com for SEO and AI search"*.
The agent runs the tool, explains the results and, if it has access to the site's code, can fix the issues.

## How the score works

Each category starts at 100. Every issue subtracts points by severity (critical 35, high 18, medium 9, low 4, info 0);
page-level issues are scaled by the share of pages affected. The overall score is a weighted average:
crawling 25%, on-page 20%, GEO 20%, structured data 15%, international 10%, B2B 10%.

## What it does not do

- **It does not measure rankings, traffic or backlinks.** A site can score 95 and still be invisible if Google has not indexed
  it yet. Check [Google Search Console](https://search.google.com/search-console) and Bing Webmaster Tools for that.
- It reads the raw HTML like most crawlers do and does not run JavaScript, so content and forms injected by scripts are not seen.
- It samples pages; run with a larger `-n` for a fuller picture.

## Roadmap

- HTML report with charts
- Core Web Vitals via the PageSpeed Insights API (optional key)
- Google Business Profile / NAP consistency hints
- More languages for reports (Spanish, Russian, Arabic)
- `llms.txt` generator from the audited pages

Ideas and bug reports are welcome in [Issues](https://github.com/henlisongliaoji-cpu/seo-geo-audit/issues).

## Contributing

```bash
git clone https://github.com/henlisongliaoji-cpu/seo-geo-audit
cd seo-geo-audit
PYTHONPATH=src python -m unittest discover -s tests
```

Tests spin up a small fake website on 127.0.0.1 with problems planted in it; no network access needed.
New checks go in `src/seo_geo_audit/audit.py`, their wording (English + Chinese) in `messages.py`.

## License

MIT
