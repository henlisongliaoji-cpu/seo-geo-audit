# seo-geo-audit

**一条命令，检查网站能不能在 Google 上被搜到，能不能在 AI 回答里被推荐（ChatGPT、Claude、Perplexity、Gemini）。**
专门为 B2B 和外贸网站设计：对外贸来说，一个靠谱询盘比一千个访客更值钱。

[English](README.md)

```bash
pipx install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit
seo-geo-audit https://你的网站.com --lang zh
```

示例报告：[中文](examples/henli-machine.com.zh.md) · [English](examples/henli-machine.com.en.md)

## 为什么要做这个工具

传统 SEO 工具是在「人人问 AI 找供应商」之前设计的。现在海外买家可能直接问 ChatGPT：
「哪些厂家做冲床 NC 伺服送料机？」，根本不看搜索结果页。想被 AI 回答引用，网站要做到三点：
**AI 搜索爬虫能进来，不靠 JavaScript 也能读到文字，内容方便被引用。**
大多数体检工具不查这些，更不会看外贸网站最关心的多语言版本、询盘入口和产品参数。

`seo-geo-audit` 一次性查完这三层，并用中文或英文告诉你先改什么。

- **零依赖**：只用 Python 标准库，Python 3.9 以上就能跑，不用配置。
- **礼貌抓取**：默认从 sitemap 抽 25 个页面，请求之间有间隔，User-Agent 如实标明身份。
- **报告好读**：终端、Markdown、JSON 三种格式，中英文可选（`--lang zh`）。
- **能给 AI 助手用**：自带 Claude Code、Codex 等 AI 编程助手可用的[技能文件](skills/seo-geo-audit/SKILL.md)。
- **能接自动化**：`--fail-under 80` 让分数低于 80 时自动报错，适合放进 CI。

## 检查哪些内容

| 类别 | 检查项 |
|---|---|
| **抓取与收录** | HTTPS、http 跳 https、带不带 www 是否统一、跳转链、服务器响应速度、robots.txt 是否存在、是否屏蔽了整站或 Google/Bing、sitemap（含索引、gzip、RSS/Atom）、sitemap 里的坏链和跳转、打不开的页面、noindex、canonical |
| **页面基础 SEO** | 标题缺失/长度/重复、描述缺失/长度/重复、H1 缺失或多个、首页 H1 没关键词、图片缺 alt、内容图片 alt 为空（能识别懒加载）、内容太少、页面语言声明、移动端 viewport |
| **AI 搜索可见性（GEO）** | 18 个爬虫的访问权限：AI 搜索类（OAI-SearchBot、ChatGPT-User、Claude-SearchBot、PerplexityBot 等）、AI 训练类（GPTBot、ClaudeBot、Google-Extended、CCBot 等）、SEO 工具类；llms.txt；只靠 JavaScript 渲染的页面；FAQ 问答内容；sameAs 品牌关联 |
| **结构化数据** | JSON-LD 是否存在且正确、首页企业信息、产品页 Product、内页面包屑、Open Graph 分享标签 |
| **多语言** | 有语言目录但没 hreflang、hreflang 代码错误、缺 x-default、没指向自己、没有互相指向 |
| **B2B 询盘转化** | 首页有没有联系/询价入口、有没有询盘表单（含 HubSpot、Marketo、Typeform 等嵌入表单）、可点击的电话/邮箱/WhatsApp、结构化数据里的地址电话、产品页参数表 |

每个问题都会标明严重程度、涉及哪些页面，以及具体怎么改。

## 安装和使用

直接从 GitHub 安装（没有发布到 PyPI）。

```bash
# 安装一次，以后用短命令（推荐）
pipx install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit
seo-geo-audit https://example.com --lang zh

# 或者用 pip 安装
pip install git+https://github.com/henlisongliaoji-cpu/seo-geo-audit

# 不安装直接运行（需要先装 uv：https://docs.astral.sh/uv/）
uvx --from git+https://github.com/henlisongliaoji-cpu/seo-geo-audit seo-geo-audit https://example.com --lang zh

# 更新到最新版
pipx upgrade seo-geo-audit
```

```bash
seo-geo-audit example.com --lang zh                     # 终端里看中文报告
seo-geo-audit example.com --lang zh -f md -o 报告.md    # 生成 Markdown 报告，发给客户或建站公司
seo-geo-audit example.com -f json > report.json         # JSON 格式，给程序用
seo-geo-audit example.com -n 60                         # 多抽一些页面
seo-geo-audit example.com --fail-under 80               # 低于 80 分返回错误码 1
```

### 在 Claude Code、Codex 里用

把 [`skills/seo-geo-audit`](skills/seo-geo-audit) 文件夹复制到 AI 助手的技能目录（例如 `~/.claude/skills/`），
然后直接说「帮我体检一下 example.com 的 SEO 和 AI 搜索」。AI 会运行工具、解释结果，
如果它能访问网站源码，还能直接帮你改。

## 分数怎么算

每个类别满分 100，按问题严重程度扣分（严重 35、高 18、中 9、低 4、提示 0）；
页面级问题按涉及页面的比例折算。总分是加权平均：抓取 25%、页面 20%、GEO 20%、结构化数据 15%、多语言 10%、B2B 10%。

## 不能做什么

- **不查排名、流量和外链。** 分数高不代表已经被收录：一个新网站可能 95 分，但 Google 还没收录它。
  收录情况请看 [Google Search Console](https://search.google.com/search-console) 和 Bing Webmaster Tools。
- 和大多数爬虫一样只读原始 HTML，不执行 JavaScript，所以脚本动态加载的内容和表单检测不到。
- 是抽样检查；想查得更全，把 `-n` 调大。

## 许可证

MIT
