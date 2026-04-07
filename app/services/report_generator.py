"""
Report generator service.
Assembles the final markdown report from AI analysis and metadata.
"""

import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Assembles final markdown reports with metadata and sources."""

    def generate(
        self,
        sector: str,
        ai_analysis: str,
        sources: list[dict],
        generation_time: float,
    ) -> str:
        """
        Generate the final markdown report.

        Args:
            sector: Sector name
            ai_analysis: Markdown analysis from Gemini
            sources: List of source dicts with title, url, snippet
            generation_time: Time taken to generate in seconds

        Returns:
            Complete markdown report string
        """
        sector_title = sector.replace("-", " ").title()
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        # Build metadata header
        header = self._build_header(sector_title, timestamp, generation_time)

        # Build sources section
        sources_section = self._build_sources(sources)

        # Build footer
        footer = self._build_footer()

        # Assemble full report
        report = f"{header}\n\n{ai_analysis}\n\n{sources_section}\n\n{footer}"

        logger.info(
            f"Report generated for {sector}: {len(report)} chars, "
            f"{len(sources)} sources"
        )

        return report

    def _build_header(
        self, sector_title: str, timestamp: str, generation_time: float
    ) -> str:
        """Build the report metadata header."""
        return f"""---
title: "Trade Opportunity Report — {sector_title} Sector (India)"
date: {timestamp}
generation_time: {generation_time:.2f}s
model: llama-3.3-70b-versatile
type: market-analysis
---

> **📊 Market Analysis Report** | Generated: {timestamp} | Analysis Time: {generation_time:.1f}s"""

    def _build_sources(self, sources: list[dict]) -> str:
        """Build the sources/references section."""
        if not sources:
            return ""

        lines = ["## 📚 Data Sources & References", ""]
        for i, source in enumerate(sources, 1):
            title = source.get("title", "Untitled")
            url = source.get("url", "#")
            snippet = source.get("snippet", "")

            lines.append(f"{i}. [{title}]({url})")
            if snippet:
                lines.append(f"   > {snippet[:150]}...")
            lines.append("")

        return "\n".join(lines)

    def _build_footer(self) -> str:
        """Build the report footer."""
        return """---

### ⚖️ Disclaimer

This report was generated using artificial intelligence and publicly available market data. 
The information provided is for **educational and informational purposes only** and should 
not be construed as financial, investment, or trade advice. Always consult qualified 
professionals before making business or investment decisions.

*Powered by Trade Opportunities API v1.0 | Google Gemini AI*
"""


# Global singleton
report_generator = ReportGenerator()
