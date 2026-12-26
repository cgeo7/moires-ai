"""A one-unit, long-only paper account on a synthetic close series."""

from decimal import Decimal


def replay(closes, starting_cash=Decimal("1000"), fee_bps=10):
    prices = [Decimal(str(value)) for value in closes]
    if not prices or any(not p.is_finite() or p <= 0 for p in prices):
        raise ValueError("Expected finite positive closes")
    cash = Decimal(str(starting_cash))
    if not cash.is_finite() or cash < 0 or not 0 <= fee_bps < 10000:
        raise ValueError("Invalid cash or fee")
    rate = Decimal(str(fee_bps)) / 10000
    units = 0
    fills = []
    for i in range(2, len(prices)):
        # Only the previous two closes determine the signal.
        change = prices[i - 1] - prices[i - 2]
        price = prices[i]
        fee = price * rate
        if change > 0 and not units and cash >= price + fee:
            cash -= price + fee
            units = 1
            side = "BUY"
        elif change < 0 and units:
            cash += price - fee
            units = 0
            side = "SELL"
        else:
            continue
        fills.append((i, side, price, fee))
    return dict(cash=cash, units=units, equity=cash + units * prices[-1], fills=fills)


if __name__ == "__main__":
    print(replay([100, 110, 105, 102]))
