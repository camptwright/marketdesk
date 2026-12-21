from datetime import date

from src.data.insights import parse_insights, parse_news
from src.utils.alerts import crossed, message


def test_parse_news_nested_and_flat_shapes_and_drops_non_https():
    items = [
        {
            "content": {
                "title": "A",
                "pubDate": "2026-12-21T17:54:29Z",
                "provider": {"displayName": "Pub"},
                "canonicalUrl": {"url": "https://x/a"},
            }
        },
        {"title": "B", "publisher": "Old", "link": "https://x/b"},
        {"content": {"title": "C", "canonicalUrl": {"url": "javascript:alert(1)"}}},
        {"content": {"title": None, "canonicalUrl": {"url": "https://x/d"}}},
    ]
    assert parse_news(items) == [
        {
            "title": "A",
            "publisher": "Pub",
            "url": "https://x/a",
            "published_at": "2026-12-21T17:54:29Z",
        },
        {"title": "B", "publisher": "Old", "url": "https://x/b", "published_at": None},
    ]


def test_parse_insights_stock_and_etf():
    stock = parse_insights(
        "AAPL",
        {
            "longName": "Apple Inc.",
            "sector": "Technology",
            "industry": "Consumer Electronics",
            "dividendYield": 0.33,
            "quoteType": "EQUITY",
        },
        {"Earnings Date": [date(2027, 1, 28)], "Ex-Dividend Date": date(2026, 11, 12)},
        [(date(2026, m, 10), 0.27) for m in (2, 5, 8, 11)] + [(date(2026, 12, 1), 0.28)],
        [],
    )
    assert stock["next_earnings"] == "2027-01-28"
    assert stock["ex_dividend_date"] == "2026-11-12"
    assert len(stock["dividends"]) == 4 and stock["dividends"][-1] == {
        "date": "2026-12-01",
        "amount": 0.28,
    }
    etf = parse_insights("VOO", {"quoteType": "ETF", "category": "Large Blend"}, {}, [], [])
    assert (
        etf["sector"] is None and etf["category"] == "Large Blend" and etf["next_earnings"] is None
    )


def test_crossed_and_message():
    assert (
        crossed("above", 100, 100)
        and crossed("above", 100, 101)
        and not crossed("above", 100, 99.99)
    )
    assert (
        crossed("below", 100, 100)
        and crossed("below", 100, 99)
        and not crossed("below", 100, 100.01)
    )
    assert message("AAPL", "above", 200, 201.5) == (
        "AAPL above $200.00",
        "AAPL is at $201.50 (alert: above $200.00).",
    )
