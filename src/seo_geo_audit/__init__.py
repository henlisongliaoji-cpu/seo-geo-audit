"""seo-geo-audit: SEO + AI-search (GEO) health check for websites, built for B2B export sites."""

__version__ = "0.1.0"
PROJECT_URL = "https://github.com/henlisongliaoji-cpu/seo-geo-audit"

from .audit import run_audit  # noqa: E402

__all__ = ["run_audit", "__version__", "PROJECT_URL"]
