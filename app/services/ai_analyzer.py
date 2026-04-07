"""
AI Analyzer service using Groq API (LLaMA 3.3 70B).
Takes collected market data and generates structured trade analysis.
"""

import logging
from groq import AsyncGroq

from app.config import get_settings

logger = logging.getLogger(__name__)


class AIAnalyzer:
    """Analyzes market data using Groq API."""

    def __init__(self):
        self._client: AsyncGroq | None = None

    def _get_client(self) -> AsyncGroq:
        """Get or create the async Groq client."""
        if self._client is None:
            settings = get_settings()
            self._client = AsyncGroq(api_key=settings.GROQ_API_KEY)
        return self._client

    async def analyze_sector(
        self, sector: str, market_data: list[dict]
    ) -> str:
        """
        Analyze collected market data for a sector using Groq.

        Args:
            sector: The sector name (e.g., "pharmaceuticals")
            market_data: List of dicts with title, snippet, content, url

        Returns:
            Structured markdown analysis string
        """
        settings = get_settings()

        # Build context from collected data
        data_context = self._build_context(market_data)

        # Construct the analysis prompt
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(sector, data_context)

        try:
            client = self._get_client()

            # Call Groq API
            response = await client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.7,
                max_tokens=4096,
            )

            analysis = response.choices[0].message.content

            if not analysis:
                raise ValueError("Empty response from Groq API")

            logger.info(
                f"Groq analysis completed for {sector}: "
                f"{len(analysis)} chars, model={settings.GROQ_MODEL}"
            )

            return analysis

        except Exception as e:
            logger.error(f"Groq API error for sector {sector}: {e}")

            # Graceful degradation: return a basic report from collected data
            return self._fallback_report(sector, market_data)

    def _build_context(self, market_data: list[dict]) -> str:
        """Build a text context from collected market data."""
        parts = []
        for i, item in enumerate(market_data, 1):
            part = f"Source {i}: {item.get('title', 'N/A')}\n"
            part += f"URL: {item.get('url', 'N/A')}\n"

            if item.get("content"):
                part += f"Content: {item['content']}\n"
            elif item.get("snippet"):
                part += f"Summary: {item['snippet']}\n"

            parts.append(part)

        return "\n---\n".join(parts)

    def _build_system_prompt(self) -> str:
        """Build the system prompt for Groq."""
        return (
            "You are an expert trade analyst specializing in Indian markets. "
            "You produce detailed, professional, data-driven markdown reports "
            "about trade opportunities in specific sectors. Your reports always "
            "include tables, bullet points, numbered recommendations, and "
            "specific data points. Write at least 800 words."
        )

    def _build_user_prompt(self, sector: str, data_context: str) -> str:
        """Build the user prompt for Groq."""
        return f"""Analyze the following collected market data about the **{sector}** sector in India 
and generate a comprehensive trade opportunities report.

## Collected Market Data:
{data_context}

## Generate a detailed markdown report with these exact sections:

# Trade Opportunity Report: {sector.replace('-', ' ').title()} Sector — India

## Executive Summary
A concise 3-4 sentence overview of the current state of the {sector} sector in India 
and the key trade opportunities.

## Market Overview
- Current market size and growth rate
- Key industry segments
- Major domestic players
- Recent developments and policy changes

## Trade Opportunities

### Export Opportunities
- Key products/services with export potential
- Target markets and demand drivers
- Competitive advantages of Indian {sector} sector

### Import Opportunities
- Products/raw materials with import demand
- Supply gap analysis
- Key source countries

## Regulatory Landscape
- Current government policies and incentives
- Trade agreements affecting the sector
- Compliance requirements
- Recent policy changes

## Risk Assessment
| Risk Factor | Severity | Mitigation Strategy |
|-------------|----------|---------------------|
(Include at least 4 risk factors)

## Investment Outlook
- Short-term outlook (6-12 months)
- Medium-term outlook (1-3 years)
- Key investment areas

## Actionable Recommendations
1. [Numbered list of 5-7 specific, actionable recommendations]

## Key Statistics
(Present any relevant statistics in a clean format)

---
*Report generated using AI analysis of current market data. 
This is for informational purposes only and does not constitute financial advice.*

IMPORTANT: Use proper markdown formatting with headers, bullet points, tables, and bold text.
Use specific numbers and data from the sources where available.
If exact data is not available, provide industry estimates with appropriate caveats.
"""

    def _fallback_report(
        self, sector: str, market_data: list[dict]
    ) -> str:
        """Generate a basic fallback report when Groq API fails."""
        sector_title = sector.replace("-", " ").title()

        sources_text = ""
        for i, item in enumerate(market_data[:5], 1):
            sources_text += (
                f"{i}. **{item.get('title', 'N/A')}**\n"
                f"   {item.get('snippet', 'No summary available.')}\n"
                f"   Source: {item.get('url', 'N/A')}\n\n"
            )

        return f"""# Trade Opportunity Report: {sector_title} Sector — India

## ⚠️ Notice
This is a simplified report generated from collected market data. 
The AI analysis service was temporarily unavailable.

## Market Data Summary
The following information was collected from current web sources 
about the {sector_title} sector in India:

{sources_text}

## Next Steps
- Retry the analysis when the AI service is available
- Review the source links above for detailed information
- Consult with industry experts for investment decisions

---
*Report generated from web search data. AI analysis was unavailable.*
"""


# Global singleton
ai_analyzer = AIAnalyzer()
