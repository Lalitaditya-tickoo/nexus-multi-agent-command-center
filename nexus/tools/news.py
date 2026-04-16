"""
News tools for NEXUS.
Uses free RSS feeds - no API keys needed.
"""
import feedparser
from datetime import datetime


# Free RSS feeds - no API key required
NEWS_FEEDS = {
    "world": [
        "http://feeds.bbci.co.uk/news/world/rss.xml",
        "https://feeds.reuters.com/reuters/worldNews",
        "https://rss.cnn.com/rss/edition_world.rss",
    ],
    "tech": [
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://www.theverge.com/rss/index.xml",
        "https://techcrunch.com/feed/",
    ],
    "india": [
        "https://www.thehindu.com/news/national/feeder/default.rss",
        "https://feeds.feedburner.com/ndtvnews-top-stories",
        "https://indianexpress.com/section/india/feed/",
    ],
    "business": [
        "https://feeds.bloomberg.com/markets/news.rss",
        "https://www.ft.com/rss/home",
    ],
}


def _fetch_feed(url: str, limit: int = 5) -> list[dict]:
    """Fetch and parse a single RSS feed."""
    try:
        feed = feedparser.parse(url, request_headers={"User-Agent": "Mozilla/5.0"})
        items = []
        for entry in feed.entries[:limit]:
            items.append({
                "title": entry.get("title", "No title"),
                "summary": entry.get("summary", "")[:300],
                "link": entry.get("link", ""),
                "published": entry.get("published", ""),
            })
        return items
    except Exception as e:
        return [{"error": f"Failed to fetch {url}: {str(e)}"}]


def register(mcp):
    @mcp.tool()
    def get_world_news(limit: int = 5) -> str:
        """
        Get the latest world news headlines from BBC, Reuters, and CNN.

        Args:
            limit: Number of headlines per source (default 5)

        Returns:
            Formatted string with latest world news
        """
        results = []
        results.append(f"WORLD NEWS — {datetime.now().strftime('%B %d, %Y %H:%M')}\n")

        for url in NEWS_FEEDS["world"][:2]:  # Use 2 sources for speed
            items = _fetch_feed(url, limit=limit)
            for item in items:
                if "error" not in item:
                    results.append(f"• {item['title']}")
                    if item.get("summary"):
                        results.append(f"  {item['summary'][:200]}...")
                    results.append("")

        return "\n".join(results) if len(results) > 1 else "No news available right now, boss."

    @mcp.tool()
    def get_tech_news(limit: int = 5) -> str:
        """
        Get the latest technology news from Ars Technica, The Verge, and TechCrunch.

        Args:
            limit: Number of headlines (default 5)

        Returns:
            Formatted tech news
        """
        results = [f"TECH NEWS — {datetime.now().strftime('%B %d, %Y %H:%M')}\n"]

        for url in NEWS_FEEDS["tech"][:2]:
            items = _fetch_feed(url, limit=limit)
            for item in items:
                if "error" not in item:
                    results.append(f"• {item['title']}")
                    if item.get("summary"):
                        results.append(f"  {item['summary'][:200]}...")
                    results.append("")

        return "\n".join(results) if len(results) > 1 else "No tech news available, boss."

    @mcp.tool()
    def get_india_news(limit: int = 5) -> str:
        """
        Get the latest news from India (The Hindu, NDTV, Indian Express).

        Args:
            limit: Number of headlines (default 5)

        Returns:
            Formatted India news
        """
        results = [f"INDIA NEWS — {datetime.now().strftime('%B %d, %Y %H:%M')}\n"]

        for url in NEWS_FEEDS["india"][:2]:
            items = _fetch_feed(url, limit=limit)
            for item in items:
                if "error" not in item:
                    results.append(f"• {item['title']}")
                    if item.get("summary"):
                        results.append(f"  {item['summary'][:200]}...")
                    results.append("")

        return "\n".join(results) if len(results) > 1 else "No India news available, boss."

    @mcp.tool()
    def get_business_news(limit: int = 5) -> str:
        """
        Get the latest business and market news.

        Args:
            limit: Number of headlines (default 5)

        Returns:
            Formatted business news
        """
        results = [f"BUSINESS NEWS — {datetime.now().strftime('%B %d, %Y %H:%M')}\n"]

        for url in NEWS_FEEDS["business"]:
            items = _fetch_feed(url, limit=limit)
            for item in items:
                if "error" not in item:
                    results.append(f"• {item['title']}")
                    if item.get("summary"):
                        results.append(f"  {item['summary'][:200]}...")
                    results.append("")

        return "\n".join(results) if len(results) > 1 else "No business news available, boss."
