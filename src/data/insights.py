"""Per-symbol context for the dashboard's detail panel: sector, upcoming
earnings, dividends and recent news, all from yfinance (no key needed).

Field shapes checked against yfinance 1.8.0 on 2026-12-21: `get_news()`
items nest everything under `content` (title, pubDate, provider.displayName,
canonicalUrl.url); `calendar` is a dict with 'Earnings Date' (a list of
dates) and 'Ex-Dividend Date'; `info.dividendYield` is already a percent;
ETFs have no `sector` but do have `category`.
"""

from __future__ import annotations

import asyncio
import time
from datetime import date, datetime
from typing import Any

import yfinance as yf

from src.utils.logging import get_logger

log = get_logger(__name__)

CACHE_SECONDS = 3600  # sector, earnings and news change slowly; spare Yahoo
_cache: dict[str, tuple[float, dict]] = {}


def _iso(value: Any) -> str | None:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value) if value else None


def parse_news(items: list[dict]) -> list[dict]:
    news = []
    for item in items or []:
        c = item.get("content") or item  # older yfinance had a flat shape
        url = (
            (c.get("canonicalUrl") or {}).get("url")
            or (c.get("clickThroughUrl") or {}).get("url")
            or c.get("link")
        )
        title = c.get("title")
        if not title or not url or not str(url).startswith("https://"):
            continue
        news.append(
            {
                "title": title,
                "publisher": (c.get("provider") or {}).get("displayName") or c.get("publisher"),
                "url": url,
                "published_at": c.get("pubDate") or c.get("displayTime"),
            }
        )
    return news


def parse_insights(
    symbol: str, info: dict, calendar: dict, dividends: list[tuple[Any, float]], news: list[dict]
) -> dict:
    earnings = (calendar or {}).get("Earnings Date") or []
    if not isinstance(earnings, list):
        earnings = [earnings]
    return {
        "symbol": symbol,
        "name": info.get("longName") or info.get("shortName"),
        "quote_type": info.get("quoteType"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "category": info.get("category"),
        "dividend_yield_percent": info.get("dividendYield"),
        "next_earnings": _iso(earnings[0]) if earnings else None,
        "ex_dividend_date": _iso((calendar or {}).get("Ex-Dividend Date")),
        "dividends": [{"date": _iso(d), "amount": float(a)} for d, a in dividends[-4:]],
        "news": parse_news(news)[:5],
    }


def _fetch_sync(symbol: str) -> dict:
    t = yf.Ticker(symbol)

    def safe(fn, default):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - one missing piece shouldn't sink the panel
            log.warning("insights.part_failed", symbol=symbol, error=str(exc))
            return default

    info = safe(lambda: t.info, {}) or {}
    calendar = safe(lambda: t.calendar, {}) or {}
    # The dividends index is a DatetimeIndex; pandas types item keys as plain Hashable
    divs = safe(lambda: [(ts.date(), v) for ts, v in t.dividends.items()], [])  # pyright: ignore[reportAttributeAccessIssue]
    news = safe(lambda: t.get_news(count=8), [])
    return parse_insights(symbol, info, calendar, divs, news)


async def get_insights(symbol: str) -> dict:
    symbol = symbol.upper()
    hit = _cache.get(symbol)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    data = await asyncio.to_thread(_fetch_sync, symbol)
    _cache[symbol] = (time.monotonic(), data)
    return data
