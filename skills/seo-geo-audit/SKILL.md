---
name: seo-geo-audit
description: Audit a website for SEO and AI-search visibility (GEO) - robots.txt and AI crawler access, sitemap, titles, H1, alt text, hreflang, structured data, llms.txt, JavaScript rendering, inquiry forms and other B2B lead-generation basics - then explain the results and the fixes in plain language. Use when the user asks to audit, check, score or review a website's SEO, AI search / ChatGPT / Perplexity visibility, GEO, robots.txt, sitemap, hreflang or schema, or asks why a site cannot be found. 网站 SEO 体检、AI 搜索可见性检查。
---

# seo-geo-audit

Run the `seo-geo-audit` command line tool on the site, then turn its findings into a short, prioritised action list.

## 1. Run the audit

Pick the first command that works:

```bash
seo-geo-audit <url> -f json -q                                   # if already installed
uvx --from git+https://github.com/henlisongliaoji-cpu/seo-geo-audit seo-geo-audit <url> -f json -q
pipx run --spec git+https://github.com/henlisongliaoji-cpu/seo-geo-audit seo-geo-audit <url> -f json -q
python -m seo_geo_audit <url> -f json -q                         # if installed with pip
```

- Add `--lang zh` when the user writes in Chinese; issue titles and fixes in the JSON will then be in Chinese.
- Use `-n 50` (or more) for large sites or when the user wants a thorough check. The default samples 25 pages.
- The JSON contains: `score`, `grade`, `scores` per category, `issues` (each with `id`, `severity`, `title`, `fix`,
  `urls`, `affected`, `params`), `passed`, `bots` (robots.txt access per crawler) and `pages`.
- If the user wants a file to share, also write `-f md -o <path>` and give them the path.

## 2. Report back

1. One line with the overall score and what it means.
2. The issues that matter, most severe first. Merge related ones, skip `info` items unless relevant, and say why
   each matters for this kind of site (e.g. an export manufacturer needs language versions and inquiry paths).
3. What is already good, in one or two lines.
4. Concrete next steps. When you can, give the exact snippet: the robots.txt lines, an `llms.txt` draft built from the
   site's real pages, Organization / Product JSON-LD filled with the site's real data, or corrected title tags.

If you have access to the site's source code, offer to make the fixes. Do not edit a live site or CMS without the
user's go-ahead.

## 3. Be honest about limits

- The tool checks whether a site is *ready* to be found. It does not measure rankings, traffic, backlinks or whether
  Google has actually indexed the site. If the score is high but the user says nobody finds them, point them to
  Google Search Console (coverage report, submit the sitemap) and their Google Business Profile.
- It does not execute JavaScript. Content or forms injected by scripts can be reported as missing; say so when that
  is a likely explanation.
- Blocking AI *training* crawlers (GPTBot, ClaudeBot, Google-Extended, CCBot) is a legitimate business choice and does
  not remove a site from AI search. Blocking AI *search* crawlers (OAI-SearchBot, ChatGPT-User, Claude-SearchBot,
  PerplexityBot) does.
