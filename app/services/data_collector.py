"""
Data collection service.
Uses DuckDuckGo search and lightweight web scraping to gather
current market data for Indian trade sectors.
"""

import logging
import asyncio
from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS

logger = logging.getLogger(__name__)


@dataclass
class MarketDataItem:
    """A single piece of collected market data."""

    title: str
    url: str
    snippet: str
    content: str = ""


class DataCollector:
    """Collects market data from web searches and scraping."""

    def __init__(self):
        self._http_client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the async HTTP client."""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(15.0),
                follow_redirects=True,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/131.0.0.0 Safari/537.36"
                    )
                },
            )
        return self._http_client

    async def search_market_data(
        self, sector: str, max_results: int = 8
    ) -> list[MarketDataItem]:
        """
        Search for current market data about the given sector in India.

        Uses multiple search queries to get comprehensive coverage:
        - Trade opportunities
        - Market trends and analysis
        - Import/export data
        - Recent news
        """
        queries = [
            f"India {sector} sector trade opportunities 2025 2026",
            f"India {sector} market trends analysis export import",
            f"India {sector} industry growth forecast investment",
        ]

        all_results: list[MarketDataItem] = []
        seen_urls: set[str] = set()

        for query in queries:
            try:
                results = await self._search_ddg(query, max_results=max_results)
                for item in results:
                    if item.url not in seen_urls:
                        seen_urls.add(item.url)
                        all_results.append(item)
            except Exception as e:
                logger.warning(f"Search failed for query '{query}': {e}")
                continue

        logger.info(
            f"Collected {len(all_results)} unique results for sector: {sector}"
        )

        # Try to enrich top results with scraped content
        if all_results:
            await self._enrich_with_content(all_results[:5])

        return all_results

    async def _search_ddg(
        self, query: str, max_results: int = 8
    ) -> list[MarketDataItem]:
        """Perform a DuckDuckGo text search."""
        try:
            # Run synchronous DuckDuckGo search in a thread pool
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                lambda: list(
                    DDGS().text(
                        query,
                        max_results=max_results,
                        region="in-en",  # India, English
                    )
                ),
            )

            items = []
            for r in results:
                items.append(
                    MarketDataItem(
                        title=r.get("title", ""),
                        url=r.get("href", r.get("link", "")),
                        snippet=r.get("body", r.get("snippet", "")),
                    )
                )

            return items

        except Exception as e:
            logger.error(f"DuckDuckGo search error: {e}")
            return []

    async def _enrich_with_content(
        self, items: list[MarketDataItem]
    ) -> None:
        """Scrape additional content from top result URLs."""
        tasks = [self._scrape_page(item) for item in items]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _scrape_page(self, item: MarketDataItem) -> None:
        """Scrape text content from a single page."""
        try:
            client = await self._get_client()
            response = await client.get(item.url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Remove script, style, nav, footer elements
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()

            # Extract text from article or main content
            article = soup.find("article") or soup.find("main") or soup.find("body")
            if article:
                text = article.get_text(separator=" ", strip=True)
                # Limit to ~2000 chars to avoid overwhelming the LLM
                item.content = text[:2000]

            logger.debug(f"Scraped {len(item.content)} chars from {item.url}")

        except Exception as e:
            logger.debug(f"Scrape failed for {item.url}: {e}")
            # Non-critical — snippet is still available

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()


# Global singleton
data_collector = DataCollector()
