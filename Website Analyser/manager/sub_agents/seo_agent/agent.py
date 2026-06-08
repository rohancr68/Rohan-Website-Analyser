import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from google.adk.agents import Agent

def seo_tool(url: str) -> dict:
    """
    Basic SEO analysis tool.
    Returns structured SEO metrics for a given URL.
    """

    try:
        response = requests.get(url, timeout=10)
        status_code = response.status_code

        if status_code != 200:
            return {
                "error": f"Website returned status code {status_code}"
            }

        soup = BeautifulSoup(response.text, "html.parser")

        # Title
        title_tag = soup.title.string.strip() if soup.title and soup.title.string else None

        # Meta Description
        meta_desc_tag = soup.find("meta", attrs={"name": "description"})
        meta_description = meta_desc_tag["content"].strip() if meta_desc_tag and meta_desc_tag.get("content") else None

        # Headings
        h1_tags = soup.find_all("h1")
        h2_tags = soup.find_all("h2")

        # Images
        images = soup.find_all("img")
        images_missing_alt = [img for img in images if not img.get("alt")]

        # Internal Links
        parsed_url = urlparse(url)
        base_domain = parsed_url.netloc

        internal_links = []
        for link in soup.find_all("a", href=True):
            href = link["href"]
            if base_domain in href or href.startswith("/"):
                internal_links.append(href)

        return {
            "status_code": status_code,
            "title_present": bool(title_tag),
            "title_length": len(title_tag) if title_tag else 0,
            "meta_description_present": bool(meta_description),
            "meta_description_length": len(meta_description) if meta_description else 0,
            "h1_count": len(h1_tags),
            "h2_count": len(h2_tags),
            "total_images": len(images),
            "images_missing_alt": len(images_missing_alt),
            "internal_links_count": len(internal_links)
        }

    except Exception as e:
        return {
            "error": str(e)
        }

seo_agent = Agent(
    name="seo_agent",
    model="gemini-3-flash-preview",
    description="SEO analysis agent",
    instruction="""
    You are an SEO analysis agent.
    When given a URL, use your SEO tool to analyze it.
    Return structured SEO results only.
    """,
    tools=[seo_tool],
)