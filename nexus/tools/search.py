"""
Web search tool for NEXUS.
Uses DuckDuckGo HTML - no API key needed.
"""
import requests
from urllib.parse import quote_plus
import re


def register(mcp):
    @mcp.tool()
    def search_web(query: str, limit: int = 5) -> str:
        """
        Search the web for information on any topic.

        Args:
            query: Search query
            limit: Number of results (default 5)

        Returns:
            Top search results with titles, snippets, and URLs
        """
        try:
            # Use DuckDuckGo instant answer API first
            instant_url = f"https://api.duckduckgo.com/?q={quote_plus(query)}&format=json&no_html=1"
            instant_response = requests.get(instant_url, timeout=10)
            instant_data = instant_response.json()

            results = [f"SEARCH RESULTS FOR: {query}\n"]

            # Add instant answer if available
            if instant_data.get("AbstractText"):
                results.append(f"SUMMARY: {instant_data['AbstractText']}")
                if instant_data.get("AbstractURL"):
                    results.append(f"Source: {instant_data['AbstractURL']}\n")

            # Add related topics
            if instant_data.get("RelatedTopics"):
                results.append("RELATED:")
                for topic in instant_data["RelatedTopics"][:limit]:
                    if isinstance(topic, dict) and topic.get("Text"):
                        results.append(f"• {topic['Text']}")
                        if topic.get("FirstURL"):
                            results.append(f"  {topic['FirstURL']}")

            # If we got no real results, try HTML search as fallback
            if len(results) <= 2:
                html_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
                html_response = requests.get(
                    html_url,
                    timeout=10,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                )
                # Parse basic results from HTML
                titles = re.findall(r'<a[^>]*class="result__a"[^>]*>(.*?)</a>', html_response.text)
                snippets = re.findall(r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', html_response.text)

                for i, (title, snippet) in enumerate(zip(titles[:limit], snippets[:limit])):
                    clean_title = re.sub(r'<[^>]+>', '', title).strip()
                    clean_snippet = re.sub(r'<[^>]+>', '', snippet).strip()
                    results.append(f"{i+1}. {clean_title}")
                    results.append(f"   {clean_snippet[:200]}")
                    results.append("")

            return "\n".join(results) if len(results) > 1 else f"No results found for '{query}', boss."

        except Exception as e:
            return f"Search failed: {str(e)}"
