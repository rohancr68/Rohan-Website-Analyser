import requests
import os
import time
import random
from google.adk.agents import Agent
from dotenv import load_dotenv

load_dotenv()

PAGESPEED_API_KEY = os.getenv("PAGESPEED_API_KEY")

# Rotate user agents to avoid bot detection
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
]

def _build_headers() -> dict:
    """Build realistic browser-like headers to bypass basic bot detection."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }

def _pagespeed_analysis(url: str, strategy: str = "mobile") -> dict:
    """
    Run Google PageSpeed Insights analysis.
    PageSpeed calls Google's servers — not the target site directly,
    so firewalls on the target site won't block this.
    """
    endpoint = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
    params = {
        "url": url,
        "strategy": strategy,
        "category": ["performance", "accessibility", "best-practices", "seo"],
    }
    if PAGESPEED_API_KEY:
        params["key"] = PAGESPEED_API_KEY

    response = requests.get(endpoint, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

def _extract_metrics(data: dict, url: str, strategy: str) -> dict:
    """Extract and structure metrics from PageSpeed response."""
    lighthouse = data.get("lighthouseResult", {})
    audits = lighthouse.get("audits", {})
    categories = lighthouse.get("categories", {})

    def score(cat): 
        return round((categories.get(cat, {}).get("score") or 0) * 100, 1)

    def audit_val(key):
        return audits.get(key, {}).get("displayValue", "N/A")

    def audit_score(key):
        raw = audits.get(key, {}).get("score")
        return round(raw * 100, 1) if raw is not None else "N/A"

    # Extract opportunities (improvement suggestions)
    opportunities = []
    for key, audit in audits.items():
        if audit.get("details", {}).get("type") == "opportunity":
            savings = audit.get("details", {}).get("overallSavingsMs", 0)
            if savings > 100:  # Only include significant savings
                opportunities.append({
                    "title": audit.get("title"),
                    "savings_ms": round(savings),
                    "description": audit.get("description", "")[:120]
                })

    opportunities.sort(key=lambda x: x["savings_ms"], reverse=True)

    return {
        "status": "success",
        "url": url,
        "strategy": strategy,
        "scores": {
            "performance": score("performance"),
            "accessibility": score("accessibility"),
            "best_practices": score("best-practices"),
            "seo": score("seo"),
        },
        "core_web_vitals": {
            "first_contentful_paint": audit_val("first-contentful-paint"),
            "largest_contentful_paint": audit_val("largest-contentful-paint"),
            "speed_index": audit_val("speed-index"),
            "time_to_interactive": audit_val("interactive"),
            "total_blocking_time": audit_val("total-blocking-time"),
            "cumulative_layout_shift": audit_val("cumulative-layout-shift"),
            "time_to_first_byte": audit_val("server-response-time"),
        },
        "audit_scores": {
            "render_blocking_resources": audit_score("render-blocking-resources"),
            "unused_javascript": audit_score("unused-javascript"),
            "unused_css": audit_score("unused-css-rules"),
            "image_optimization": audit_score("uses-optimized-images"),
            "text_compression": audit_score("uses-text-compression"),
        },
        "top_opportunities": opportunities[:5],  # Top 5 improvements
    }

def performance_tool(url: str, strategy: str = "both") -> dict:
    """
    Analyze website performance using Google PageSpeed Insights.

    Args:
        url: The website URL to analyze
        strategy: Analysis strategy - 'mobile', 'desktop', or 'both' (default)

    Returns:
        Structured performance metrics and improvement opportunities.

    Note:
        PageSpeed Insights analyzes sites from Google's servers, so it can
        reach sites behind firewalls that block direct requests. If a site
        blocks PageSpeed itself, a descriptive error is returned.
    """
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    strategies = ["mobile", "desktop"] if strategy == "both" else [strategy]
    results = {}

    for s in strategies:
        try:
            # Small delay between requests to avoid rate limiting
            if len(strategies) > 1 and s == "desktop":
                time.sleep(1)

            data = _pagespeed_analysis(url, s)
            results[s] = _extract_metrics(data, url, s)

        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response else "unknown"

            if status_code == 400:
                results[s] = {
                    "status": "error",
                    "url": url,
                    "message": "Invalid URL or the site blocked PageSpeed analysis entirely (e.g. strict WAF/firewall). Try checking the URL is publicly accessible.",
                }
            elif status_code == 403:
                results[s] = {
                    "status": "error",
                    "url": url,
                    "message": "Access denied by PageSpeed API. Check your PAGESPEED_API_KEY is valid and has quota.",
                }
            elif status_code == 429:
                results[s] = {
                    "status": "error",
                    "url": url,
                    "message": "PageSpeed API rate limit hit. Wait a moment and retry.",
                }
            else:
                results[s] = {
                    "status": "error",
                    "url": url,
                    "message": f"PageSpeed API error (HTTP {status_code}): {str(e)}",
                }

        except requests.exceptions.Timeout:
            results[s] = {
                "status": "error",
                "url": url,
                "message": "Request timed out. The site may be slow or unreachable.",
            }

        except Exception as e:
            results[s] = {
                "status": "error",
                "url": url,
                "message": f"Unexpected error: {str(e)}",
            }

    # Return combined or single result
    if strategy == "both":
        return {"status": "success", "url": url, "results": results}
    return results.get(strategy, {"status": "error", "message": "No results."})


performance_agent = Agent(
    name="performance_agent",
    model="gemini-3-flash-preview",
    description="Website performance analysis agent using Google PageSpeed Insights",
    instruction="""
    You are a website performance analysis agent.

    When given a URL:
    1. Use the performance_tool to analyze both mobile and desktop performance.
    2. Interpret the scores clearly:
       - 90-100: Good 
       - 50-89: Needs Improvement 
       - 0-49: Poor 
    3. Highlight Core Web Vitals (LCP, CLS, TBT) as these affect Google ranking.
    4. List the top opportunities for improvement with estimated time savings.
    5. Return a structured, readable performance report.

    If a site cannot be analyzed (firewall, private network, invalid URL), 
    clearly explain why and suggest alternatives like testing on a staging URL.

    Do not fabricate metrics. Only report what the tool returns.
    """,
    tools=[performance_tool],
)