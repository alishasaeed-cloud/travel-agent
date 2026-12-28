"""Free web search for the agent (DuckDuckGo via the `ddgs` library). No API key needed."""
import time

from crewai.tools import BaseTool
from ddgs import DDGS
from pydantic import BaseModel, Field, PrivateAttr


class SearchInput(BaseModel):
    query: str = Field(..., description="A short, specific web search query.")


def run_search(query: str, max_results: int = 6, timelimit: str | None = None) -> list[dict]:
    """Search DuckDuckGo first; if it is busy, let ddgs try its other free engines."""
    for attempt, backend in enumerate(("duckduckgo", "auto", "auto")):
        try:
            results = DDGS(timeout=15).text(
                query, max_results=max_results, timelimit=timelimit, backend=backend
            )
            if results:
                return results
        except Exception:
            pass  # rate limit or network hiccup: wait a little and retry
        time.sleep(1.5 * (attempt + 1))
    return []


def read_page(url: str, limit: int = 2500) -> str:
    """Return the start of a web page as plain text ('' if it cannot be read)."""
    try:
        page = DDGS(timeout=10).extract(url, fmt="text_plain")
        content = page.get("content", "")
        return content[:limit] if isinstance(content, str) else ""
    except Exception:
        return ""


class DuckDuckGoSearchTool(BaseTool):
    name: str = "web_search"
    description: str = (
        "Search the web. Returns titles, links, summaries and the text of the top pages. "
        "Input is a short search query."
    )
    args_schema: type[BaseModel] = SearchInput
    max_results: int = 6
    pages_to_read: int = 2
    timelimit: str | None = None  # None, "d", "w", "m" or "y"

    _sources: dict = PrivateAttr(default_factory=dict)  # url -> title

    @property
    def sources(self) -> dict:
        return self._sources

    def _run(self, query: str) -> str:
        results = run_search(query, self.max_results, self.timelimit)
        if not results:
            return "No results. Try a different, shorter query."

        blocks = []
        for i, item in enumerate(results):
            title = item.get("title", "Untitled")
            url = item.get("href", "")
            if not url.startswith("http"):
                continue
            self._sources[url] = title
            block = f"TITLE: {title}\nURL: {url}\nSUMMARY: {item.get('body', '')}"
            if i < self.pages_to_read:
                text = read_page(url)
                if text:
                    block += f"\nPAGE TEXT: {text}"
            blocks.append(block)
        return "\n\n---\n\n".join(blocks)
