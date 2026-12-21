"""Price-alert crossing check and the Discord message, kept pure for tests."""

from __future__ import annotations


def crossed(direction: str, target: float, price: float) -> bool:
    return price >= target if direction == "above" else price <= target


def message(symbol: str, direction: str, target: float, price: float) -> tuple[str, str]:
    return (
        f"{symbol} {direction} ${target:,.2f}",
        f"{symbol} is at ${price:,.2f} (alert: {direction} ${target:,.2f}).",
    )


def alerts_enabled() -> bool:
    from config.settings import get_settings

    s = get_settings()
    return bool(s.alert_discord_webhook_url)
