from functools import lru_cache

import requests

FX_API_URL = "https://api.frankfurter.app/latest"


@lru_cache(maxsize=None)  # cache: each currency is only fetched once per run
def get_fx_rate(from_currency, to_currency="CAD"):
    """Get the exchange rate from one currency to another.
    Returns (rate, rate_date), so we can record which rate was used."""

    from_currency = from_currency.strip().upper()
    to_currency = to_currency.strip().upper()

    # No conversion needed if the currencies already match.
    if from_currency == to_currency:
        return 1.0, None

    try:
        response = requests.get(
            FX_API_URL,
            params={"from": from_currency, "to": to_currency},  # query parameters
            timeout=10,  # don't hang forever
        )
        response.raise_for_status()  # turn 4xx/5xx status codes into errors
    except requests.RequestException as e:
        # Fail clearly, with a useful message, instead of crashing silently.
        raise RuntimeError(f"Couldn't get FX rate {from_currency}->{to_currency}: {e}")

    data = response.json()  # JSON text -> Python dictionary
    rate = data["rates"].get(to_currency)

    if rate is None:
        raise RuntimeError(f"No rate returned for {from_currency}->{to_currency}")

    return rate, data["date"]


def convert_to_cad(amount, currency):
    """Convert an amount to CAD. Returns (cad_amount, rate, rate_date)."""
    rate, rate_date = get_fx_rate(currency, "CAD")
    return round(amount * rate, 2), rate, rate_date


# Quick test when you run "python3 fx.py" directly.
if __name__ == "__main__":
    print("USD -> CAD:", get_fx_rate("USD"))
    print("CAD -> CAD:", get_fx_rate("CAD"))
    print("5,110 USD in CAD:", convert_to_cad(5110.00, "USD"))
