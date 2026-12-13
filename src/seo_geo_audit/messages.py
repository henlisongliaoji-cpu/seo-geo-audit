"""User-facing text in English and Simplified Chinese.

Each issue id maps to {"en": (title, fix), "zh": (title, fix)}. Titles and fixes are str.format templates.
"""

from __future__ import annotations

from typing import Dict, Tuple

CATEGORIES: Dict[str, Dict[str, str]] = {
    "crawl": {"en": "Crawling & indexing", "zh": "抓取与收录"},
    "onpage": {"en": "On-page SEO", "zh": "页面基础 SEO"},
    "geo": {"en": "AI search visibility (GEO)", "zh": "AI 搜索可见性（GEO）"},
    "schema": {"en": "Structured data", "zh": "结构化数据"},
    "intl": {"en": "International / multilingual", "zh": "多语言与国际化"},
    "b2b": {"en": "B2B lead generation", "zh": "B2B 询盘转化"},
}

SEVERITIES: Dict[str, Dict[str, str]] = {
    "critical": {"en": "CRITICAL", "zh": "严重"},
    "high": {"en": "HIGH", "zh": "高"},
    "medium": {"en": "MEDIUM", "zh": "中"},
    "low": {"en": "LOW", "zh": "低"},
    "info": {"en": "INFO", "zh": "提示"},
}

ISSUES: Dict[str, Dict[str, Tuple[str, str]]] = {
    # --- crawl -------------------------------------------------------------------------------------
    "fetch_failed": {
        "en": ("The homepage could not be fetched ({error})", "Check DNS, the TLS certificate and that the server is up."),
        "zh": ("首页无法访问（{error}）", "检查域名解析、SSL 证书和服务器是否正常运行。"),
    },
    "homepage_status": {
        "en": ("The homepage returns HTTP {status}", "The homepage must return 200. Fix the server or redirect rules."),
        "zh": ("首页返回 HTTP {status}", "首页必须返回 200，请检查服务器或跳转规则。"),
    },
    "no_https": {
        "en": ("The site is not served over HTTPS", "Install a TLS certificate (free with Let's Encrypt) and redirect all HTTP traffic to HTTPS."),
        "zh": ("网站没有使用 HTTPS", "安装 SSL 证书（Let's Encrypt 免费），并把所有 http 访问 301 跳转到 https。"),
    },
    "http_not_redirected": {
        "en": ("http:// does not redirect to https://", "Add a site-wide 301 redirect from HTTP to HTTPS."),
        "zh": ("http:// 没有跳转到 https://", "在服务器上设置全站 http → https 的 301 跳转。"),
    },
    "redirect_chain": {
        "en": ("The homepage goes through {count} redirects before loading", "Redirect straight to the final URL in one hop."),
        "zh": ("打开首页要经过 {count} 次跳转", "把跳转规则合并成一次，直接跳到最终网址。"),
    },
    "host_duplicate": {
        "en": ("Both {a} and {b} serve the site without redirecting", "Pick one host (www or non-www) and 301-redirect the other to it."),
        "zh": ("{a} 和 {b} 两个地址都能直接打开网站，没有互相跳转", "确定一个主域名（带不带 www），把另一个 301 跳转过去。"),
    },
    "slow_homepage": {
        "en": ("The homepage took {seconds}s to respond", "Aim for under 1s server response: caching, a CDN or faster hosting."),
        "zh": ("首页响应用了 {seconds} 秒", "服务器响应最好在 1 秒内：开缓存、用 CDN 或换更快的主机。"),
    },
    "robots_missing": {
        "en": ("No robots.txt file", "Add /robots.txt that allows crawling and lists your sitemap."),
        "zh": ("没有 robots.txt 文件", "在网站根目录添加 robots.txt，允许抓取并写上 sitemap 地址。"),
    },
    "robots_blocks_all": {
        "en": ("robots.txt blocks all crawlers from the whole site", "Remove 'Disallow: /' under 'User-agent: *' unless the site is meant to be hidden."),
        "zh": ("robots.txt 禁止所有爬虫抓取整个网站", "删掉 'User-agent: *' 下面的 'Disallow: /'，除非你是故意不让搜索引擎收录。"),
    },
    "search_bot_blocked": {
        "en": ("robots.txt blocks search engine crawlers: {bots}", "Allow these crawlers, otherwise the site cannot rank in their search results."),
        "zh": ("robots.txt 屏蔽了搜索引擎爬虫：{bots}", "放开这些爬虫，否则网站在这些搜索引擎里不会有排名。"),
    },
    "sitemap_missing": {
        "en": ("No XML sitemap found", "Generate /sitemap.xml with every indexable page and reference it in robots.txt."),
        "zh": ("找不到 XML 网站地图（sitemap）", "生成 /sitemap.xml，列出所有要收录的页面，并写进 robots.txt。"),
    },
    "sitemap_not_in_robots": {
        "en": ("The sitemap is not referenced in robots.txt", "Add a line 'Sitemap: https://your-domain/sitemap.xml' to robots.txt."),
        "zh": ("robots.txt 里没有写 sitemap 地址", "在 robots.txt 加一行 'Sitemap: https://你的域名/sitemap.xml'。"),
    },
    "sitemap_failed": {
        "en": ("{count} sitemap file(s) could not be read", "Make sure every sitemap URL returns 200 with valid XML."),
        "zh": ("有 {count} 个 sitemap 文件读不了", "确认每个 sitemap 地址都返回 200，并且是有效的 XML。"),
    },
    "sitemap_bad_urls": {
        "en": ("Sitemap lists URLs that redirect or fail", "List only final, 200-status canonical URLs in the sitemap."),
        "zh": ("sitemap 里有会跳转或打不开的网址", "sitemap 里只放最终的、返回 200 的规范网址。"),
    },
    "page_errors": {
        "en": ("Pages return errors", "Fix or redirect broken pages and remove them from the sitemap and internal links."),
        "zh": ("有页面打不开（返回错误）", "修好或 301 跳转这些页面，并从 sitemap 和站内链接里去掉。"),
    },
    "noindex": {
        "en": ("Pages are marked noindex", "Remove the noindex directive from pages you want found in search and AI answers."),
        "zh": ("有页面设置了 noindex（禁止收录）", "要被搜到的页面，去掉 noindex 设置。"),
    },
    "canonical_missing": {
        "en": ("Pages have no canonical URL", "Add <link rel=\"canonical\"> pointing to the page's preferred URL."),
        "zh": ("页面没有 canonical 规范网址", "在每个页面加 <link rel=\"canonical\">，指向自己的标准网址。"),
    },
    "canonical_elsewhere": {
        "en": ("Pages declare a canonical URL pointing to a different page", "Check these are intentional; otherwise make each page canonical to itself."),
        "zh": ("页面的 canonical 指向了别的网址", "确认是不是故意的；如果不是，让每个页面的 canonical 指向自己。"),
    },
    # --- on-page -----------------------------------------------------------------------------------
    "title_missing": {
        "en": ("Pages have no <title>", "Give every page a unique title with its main keyword and your brand."),
        "zh": ("页面没有标题（title）", "每个页面写一个独立标题，包含主关键词和品牌名。"),
    },
    "title_length": {
        "en": ("Page titles are too long (>65 chars) or too short (<15)", "Keep titles around 30–60 characters so they are not cut off in results."),
        "zh": ("页面标题太长（超过 65 字符）或太短（少于 15）", "标题控制在 30–60 个字符，避免在搜索结果里被截断。"),
    },
    "title_duplicate": {
        "en": ("Several pages share the same title", "Write a unique title for every page."),
        "zh": ("多个页面用了相同的标题", "每个页面写不同的标题。"),
    },
    "desc_missing": {
        "en": ("Pages have no meta description", "Write a 120–160 character description that sells the page and includes the keyword."),
        "zh": ("页面没有 meta description（描述）", "写一段 120–160 字符的描述，包含关键词，并吸引人点击。"),
    },
    "desc_length": {
        "en": ("Meta descriptions are too long (>160 chars) or too short (<50)", "Aim for 120–160 characters."),
        "zh": ("页面描述太长（超过 160 字符）或太短（少于 50）", "控制在 120–160 个字符。"),
    },
    "desc_duplicate": {
        "en": ("Several pages share the same meta description", "Write a unique description for every page."),
        "zh": ("多个页面用了相同的描述", "每个页面写不同的描述。"),
    },
    "h1_missing": {
        "en": ("Pages have no H1 heading", "Add one H1 that says what the page is about, including the main keyword."),
        "zh": ("页面没有 H1 大标题", "每个页面加一个 H1，说清楚页面讲什么，包含主关键词。"),
    },
    "h1_multiple": {
        "en": ("Pages have more than one H1", "Use a single H1 per page and H2/H3 for sections."),
        "zh": ("页面有多个 H1", "每页只用一个 H1，小节用 H2、H3。"),
    },
    "h1_title_mismatch": {
        "en": ("The homepage H1 shares no keyword with the title (H1: \"{h1}\")", "Put your core keyword (e.g. product or service + location) in the homepage H1; slogans alone don't rank."),
        "zh": ("首页 H1 和标题没有共同关键词（H1：“{h1}”）", "首页 H1 要包含核心关键词（比如产品/服务 + 地区），光写口号没有排名。"),
    },
    "img_alt_missing": {
        "en": ("{count} image(s) have no alt attribute", "Describe each meaningful image in its alt text (product name, model, material)."),
        "zh": ("有 {count} 张图片没有 alt 文字", "给有意义的图片写 alt，比如产品名、型号、材质。"),
    },
    "img_alt_empty": {
        "en": ("{count} content image(s) have an empty alt attribute (alt=\"\")", "Empty alt is only right for decorative images. Describe product and project photos so search engines and AI can understand them."),
        "zh": ("有 {count} 张内容图片的 alt 是空的（alt=\"\"）", "空 alt 只适合装饰图。产品图、案例图要写清楚内容，搜索引擎和 AI 才看得懂。"),
    },
    "thin_content": {
        "en": ("Pages have thin content (under {min_words} words)", "Add useful detail: specs, applications, FAQs, case studies."),
        "zh": ("页面内容太少（不到 {min_words} 词）", "补充有用的内容：技术参数、应用场景、常见问题、案例。"),
    },
    "lang_missing": {
        "en": ("Pages have no <html lang> attribute", "Declare the page language, e.g. <html lang=\"en\">."),
        "zh": ("页面没有声明语言（<html lang>）", "声明页面语言，例如 <html lang=\"en\">。"),
    },
    "viewport_missing": {
        "en": ("Pages have no mobile viewport tag", "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">."),
        "zh": ("页面没有移动端 viewport 设置", "加上 <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">。"),
    },
    # --- international -----------------------------------------------------------------------------
    "hreflang_missing_multilang": {
        "en": ("Language versions found ({langs}) but no hreflang tags", "Add hreflang link tags on every page pointing to each language version plus x-default."),
        "zh": ("发现多语言版本（{langs}），但没有 hreflang 标签", "每个页面加 hreflang 标签，指向各语言版本，并加 x-default。"),
    },
    "single_language": {
        "en": ("Only one language version detected", "Export sites win more inquiries with pages in their buyers' languages (e.g. Spanish, Russian, Arabic)."),
        "zh": ("只发现一种语言版本", "外贸网站做目标市场的语言版本（如西语、俄语、阿语）能明显增加询盘。"),
    },
    "hreflang_invalid": {
        "en": ("Invalid hreflang codes: {codes}", "Use ISO 639-1 language codes, optionally with an ISO 3166-1 region (e.g. en, es-MX, x-default)."),
        "zh": ("hreflang 代码写错了：{codes}", "使用 ISO 639-1 语言代码，可加 ISO 3166-1 地区代码（如 en、es-MX、x-default）。"),
    },
    "hreflang_no_xdefault": {
        "en": ("hreflang sets have no x-default", "Add hreflang=\"x-default\" pointing to your default language version."),
        "zh": ("hreflang 里没有 x-default", "加一个 hreflang=\"x-default\"，指向默认语言版本。"),
    },
    "hreflang_no_self": {
        "en": ("hreflang sets do not include the page itself", "Each page's hreflang set must include a self-referencing entry."),
        "zh": ("hreflang 没有包含页面自己", "每个页面的 hreflang 里都要有一条指向自己。"),
    },
    "hreflang_not_reciprocal": {
        "en": ("hreflang links are not reciprocal", "If page A lists page B as an alternate, page B must list page A too."),
        "zh": ("hreflang 没有互相指向", "A 页面指向 B 页面，B 页面也必须指回 A 页面。"),
    },
    # --- structured data ---------------------------------------------------------------------------
    "jsonld_missing": {
        "en": ("No structured data (JSON-LD) found", "Add Organization, Product, BreadcrumbList and FAQPage JSON-LD. It helps both Google and AI assistants understand the site."),
        "zh": ("没有结构化数据（JSON-LD）", "加上 Organization、Product、BreadcrumbList、FAQPage 等 JSON-LD，帮助 Google 和 AI 理解网站。"),
    },
    "jsonld_errors": {
        "en": ("Pages contain invalid JSON-LD", "Fix the JSON syntax; test with Google's Rich Results Test."),
        "zh": ("页面里有写错的 JSON-LD", "修正 JSON 语法，可以用 Google 富媒体搜索结果测试工具检查。"),
    },
    "org_schema_missing": {
        "en": ("The homepage has no Organization / LocalBusiness schema", "Add Organization (or LocalBusiness) JSON-LD with name, logo, url, address, contact and sameAs."),
        "zh": ("首页没有 Organization / LocalBusiness 企业信息结构化数据", "加上企业 JSON-LD：名称、logo、网址、地址、联系方式和 sameAs。"),
    },
    "product_schema_missing": {
        "en": ("Product pages have no Product schema", "Add Product JSON-LD with name, image, description, brand, model and sku."),
        "zh": ("产品页没有 Product 结构化数据", "产品页加 Product JSON-LD：名称、图片、描述、品牌、型号、SKU。"),
    },
    "breadcrumb_missing": {
        "en": ("Inner pages have no BreadcrumbList schema", "Add BreadcrumbList JSON-LD to show the page's place in the site."),
        "zh": ("内页没有面包屑（BreadcrumbList）结构化数据", "内页加 BreadcrumbList JSON-LD，标明页面层级。"),
    },
    "og_missing": {
        "en": ("Pages have no Open Graph tags", "Add og:title, og:description and og:image so links look good on LinkedIn, WhatsApp and chat apps."),
        "zh": ("页面没有 Open Graph 分享标签", "加 og:title、og:description、og:image，让链接分享到 LinkedIn、WhatsApp 时显示好看。"),
    },
    # --- GEO / AI search ---------------------------------------------------------------------------
    "ai_search_blocked": {
        "en": ("robots.txt blocks AI search / answer crawlers: {bots}", "Allow these crawlers if you want to be cited in ChatGPT, Claude, Perplexity and similar answers."),
        "zh": ("robots.txt 屏蔽了 AI 搜索爬虫：{bots}", "想在 ChatGPT、Claude、Perplexity 等 AI 回答里被推荐，就要放开这些爬虫。"),
    },
    "ai_training_blocked": {
        "en": ("robots.txt blocks AI training crawlers: {bots}", "This is a business choice. Blocking them does not remove you from AI search, but it can reduce how well models know your brand."),
        "zh": ("robots.txt 屏蔽了 AI 训练爬虫：{bots}", "这是商业选择。屏蔽它们不影响 AI 搜索，但 AI 模型对你品牌的了解可能会变少。"),
    },
    "seo_tools_blocked": {
        "en": ("robots.txt blocks SEO tool crawlers: {bots}", "No ranking impact, but you and your agency cannot see backlink data for this site in those tools."),
        "zh": ("robots.txt 屏蔽了 SEO 工具爬虫：{bots}", "不影响排名，但你和你的 SEO 服务商就没法在这些工具里看这个网站的外链数据。"),
    },
    "llms_txt_missing": {
        "en": ("No /llms.txt file", "Optional but cheap: add /llms.txt summarising who you are, what you sell and your key pages for AI assistants."),
        "zh": ("没有 /llms.txt 文件", "可选但成本低：加一个 /llms.txt，给 AI 助手概括你是谁、卖什么、重点页面有哪些。"),
    },
    "js_rendered": {
        "en": ("Pages have almost no text in the raw HTML (likely rendered by JavaScript)", "Most AI crawlers do not run JavaScript. Use server-side rendering or static generation so text is in the HTML."),
        "zh": ("页面原始 HTML 里几乎没有文字（可能靠 JavaScript 渲染）", "大部分 AI 爬虫不执行 JavaScript。改用服务端渲染或静态生成，让文字直接出现在 HTML 里。"),
    },
    "faq_missing": {
        "en": ("No FAQ / question-and-answer content found", "Add FAQ sections answering real buyer questions (MOQ, lead time, materials, tolerances). AI answers love quotable Q&A."),
        "zh": ("没有常见问题（FAQ）或问答类内容", "加 FAQ，回答买家真实问题（起订量、交期、材料、精度），AI 回答最喜欢引用这种问答内容。"),
    },
    "org_sameas_missing": {
        "en": ("Organization schema has no sameAs links", "Add sameAs links to your LinkedIn, YouTube, Alibaba or other official profiles so AI can identify your brand."),
        "zh": ("企业结构化数据里没有 sameAs 链接", "在 sameAs 里加上 LinkedIn、YouTube、阿里巴巴等官方主页，让 AI 能认出你的品牌。"),
    },
    # --- B2B ---------------------------------------------------------------------------------------
    "contact_link_missing": {
        "en": ("No contact / quote page linked from the homepage", "Link a clear 'Contact' or 'Get a quote' page from the main navigation."),
        "zh": ("首页上找不到联系或询价页面的链接", "在主导航放一个明显的「联系我们」或「获取报价」入口。"),
    },
    "lead_form_missing": {
        "en": ("No inquiry form found on the audited pages", "Add a short inquiry form (name, email, message, attachment). Forms injected by JavaScript are not detected."),
        "zh": ("检查的页面里没有发现询盘表单", "加一个简短的询盘表单（姓名、邮箱、留言、附件）。注意：用 JavaScript 动态加载的表单本工具检测不到。"),
    },
    "direct_contact_missing": {
        "en": ("The homepage has no clickable phone, email or WhatsApp link", "Add tel:, mailto: and WhatsApp links in the header or footer."),
        "zh": ("首页没有可点击的电话、邮箱或 WhatsApp 链接", "在页头或页脚加上 tel:、mailto: 和 WhatsApp 链接。"),
    },
    "whatsapp_missing": {
        "en": ("No WhatsApp contact link found", "Many overseas B2B buyers prefer WhatsApp. Consider a wa.me link."),
        "zh": ("没有 WhatsApp 联系方式", "很多海外 B2B 买家习惯用 WhatsApp，可以加一个 wa.me 链接。"),
    },
    "nap_schema_missing": {
        "en": ("No address or phone in structured data", "Add address and telephone to your Organization/LocalBusiness schema; keep them identical to Google Business Profile and directories."),
        "zh": ("结构化数据里没有地址或电话", "在企业结构化数据里加地址和电话，并和 Google 商家资料、企业目录上的信息保持一致。"),
    },
    "product_specs_missing": {
        "en": ("Product pages have no specification table", "Add a spec table (model, capacity, dimensions, power, materials). Buyers and AI both look for hard numbers."),
        "zh": ("产品页没有参数表", "加上参数表（型号、能力、尺寸、功率、材料），买家和 AI 都看重具体数据。"),
    },
    "no_product_pages": {
        "en": ("No product pages identified among the audited pages", "If you sell products, give each one its own page (URL containing /product/ or Product schema)."),
        "zh": ("检查的页面里没识别出产品页", "如果卖产品，每个产品单独做一页（网址带 /product/ 或加 Product 结构化数据）。"),
    },
}

PASSES: Dict[str, Dict[str, str]] = {
    "https_ok": {"en": "Served over HTTPS", "zh": "已使用 HTTPS"},
    "http_redirect_ok": {"en": "HTTP redirects to HTTPS", "zh": "http 已跳转到 https"},
    "host_ok": {"en": "One canonical host (www / non-www redirect works)", "zh": "带不带 www 已统一跳转"},
    "robots_ok": {"en": "robots.txt present", "zh": "有 robots.txt"},
    "sitemap_ok": {"en": "XML sitemap found with {count} URLs", "zh": "有 sitemap，共 {count} 个网址"},
    "ai_search_ok": {"en": "AI search crawlers are allowed", "zh": "允许 AI 搜索爬虫抓取"},
    "llms_txt_ok": {"en": "/llms.txt present", "zh": "有 /llms.txt"},
    "jsonld_ok": {"en": "Structured data types: {types}", "zh": "结构化数据类型：{types}"},
    "org_schema_ok": {"en": "Organization / LocalBusiness schema on the homepage", "zh": "首页有企业信息结构化数据"},
    "hreflang_ok": {"en": "hreflang present ({count} language codes)", "zh": "有 hreflang（{count} 种语言代码）"},
    "contact_link_ok": {"en": "Contact / quote page linked from the homepage", "zh": "首页有联系/询价入口"},
    "lead_form_ok": {"en": "Inquiry form found", "zh": "有询盘表单"},
    "whatsapp_ok": {"en": "WhatsApp contact link found", "zh": "有 WhatsApp 联系方式"},
    "faq_ok": {"en": "FAQ / Q&A content found", "zh": "有 FAQ 问答内容"},
    "server_rendered_ok": {"en": "Text content is present in the raw HTML (AI crawlers can read it)", "zh": "文字直接在 HTML 里（AI 爬虫能读到）"},
}

UI: Dict[str, Dict[str, str]] = {
    "report_title": {"en": "SEO + GEO audit", "zh": "SEO + AI 搜索体检报告"},
    "overall": {"en": "Overall score", "zh": "总分"},
    "audited": {"en": "Pages audited", "zh": "检查页面数"},
    "date": {"en": "Date", "zh": "日期"},
    "category": {"en": "Category", "zh": "类别"},
    "score": {"en": "Score", "zh": "得分"},
    "issues": {"en": "Issues", "zh": "问题"},
    "issues_found": {"en": "Issues to fix (most important first)", "zh": "需要修改的问题（按重要程度排序）"},
    "how_to_fix": {"en": "How to fix", "zh": "怎么改"},
    "affected": {"en": "Affected pages", "zh": "涉及页面"},
    "examples": {"en": "Examples", "zh": "例如"},
    "passed": {"en": "What is already good", "zh": "已经做好的"},
    "ai_access": {"en": "Crawler access (robots.txt)", "zh": "爬虫访问权限（robots.txt）"},
    "bot": {"en": "Crawler", "zh": "爬虫"},
    "operator": {"en": "Used by", "zh": "用途"},
    "purpose": {"en": "Type", "zh": "类型"},
    "status": {"en": "Status", "zh": "状态"},
    "allowed": {"en": "allowed", "zh": "允许"},
    "blocked": {"en": "BLOCKED", "zh": "已屏蔽"},
    "explicit": {"en": "named in robots.txt", "zh": "单独写明"},
    "pages": {"en": "Pages audited", "zh": "检查的页面"},
    "words": {"en": "Words", "zh": "词数"},
    "title_len": {"en": "Title len", "zh": "标题长度"},
    "none": {"en": "No issues found.", "zh": "没有发现问题。"},
    "purpose_search": {"en": "search", "zh": "搜索引擎"},
    "purpose_ai-search": {"en": "AI search", "zh": "AI 搜索"},
    "purpose_training": {"en": "AI training", "zh": "AI 训练"},
    "purpose_seo-tool": {"en": "SEO tool", "zh": "SEO 工具"},
    "footer": {"en": "Generated by seo-geo-audit {version} · {url}", "zh": "由 seo-geo-audit {version} 生成 · {url}"},
    "note_sample": {
        "en": "Checks run on a sample of pages from the sitemap; rankings and backlinks are not measured.",
        "zh": "检查基于从 sitemap 抽样的页面；不包含排名和外链数据。",
    },
}


def t(key: str, lang: str, **params) -> str:
    entry = UI.get(key, {})
    text = entry.get(lang) or entry.get("en") or key
    return text.format(**params) if params else text
