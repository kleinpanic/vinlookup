"""Look up vehicle details for a VIN using the NHTSA vPIC DecodeVin API."""

import re
import sys

import requests

API_URL = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVin/{vin}?format=json"
TIMEOUT_SECONDS = 15

# 17 characters, digits and capital letters except I, O and Q.
VIN_PATTERN = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")

_TRANSLITERATION = {
    **{str(d): d for d in range(10)},
    "A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "G": 7, "H": 8,
    "J": 1, "K": 2, "L": 3, "M": 4, "N": 5, "P": 7, "R": 9,
    "S": 2, "T": 3, "U": 4, "V": 5, "W": 6, "X": 7, "Y": 8, "Z": 9,
}  # fmt: skip
_WEIGHTS = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)


def validate_vin(vin):
    """Return an error message if ``vin`` is not a well-formed VIN, else None."""
    if len(vin) != 17:
        return f"A VIN must be 17 characters long (got {len(vin)})."
    if not VIN_PATTERN.match(vin):
        return "A VIN may only contain digits and letters other than I, O and Q."
    return None


def check_digit_ok(vin):
    """Return True if position 9 holds the correct check digit.

    The check digit is mandatory for North American vehicles only, so a
    mismatch is reported as a warning rather than an error.
    """
    total = sum(_TRANSLITERATION[c] * w for c, w in zip(vin, _WEIGHTS))
    remainder = total % 11
    expected = "X" if remainder == 10 else str(remainder)
    return vin[8] == expected


def get_vehicle_info_by_vin(vin):
    """Decode ``vin`` with the NHTSA API.

    Returns the list of result rows on success, or a dict with an
    ``"error"`` message on failure.
    """
    url = API_URL.format(vin=vin)
    try:
        response = requests.get(url, timeout=TIMEOUT_SECONDS)
    except requests.Timeout:
        return {"error": "The NHTSA API did not respond in time. Try again later."}
    except requests.ConnectionError:
        return {"error": "Could not reach the NHTSA API. Check your internet connection."}
    except requests.RequestException as exc:
        return {"error": f"Request to the NHTSA API failed: {exc}"}

    if response.status_code != 200:
        return {"error": f"Request failed. Status code: {response.status_code}"}

    try:
        data = response.json()
    except ValueError:
        return {"error": "The NHTSA API returned a response that is not valid JSON."}

    results = data.get("Results") if isinstance(data, dict) else None
    if results:
        return results
    return {"error": "No results found"}


def main():
    try:
        vin = input("Enter the VIN: ").strip().upper()
    except (EOFError, KeyboardInterrupt):
        print()
        return 1

    problem = validate_vin(vin)
    if problem:
        print(problem, file=sys.stderr)
        return 1
    if not check_digit_ok(vin):
        print(
            "Warning: the check digit (9th character) does not match; the VIN may be mistyped.",
            file=sys.stderr,
        )

    vehicle_info = get_vehicle_info_by_vin(vin)

    if isinstance(vehicle_info, dict):
        print(vehicle_info["error"], file=sys.stderr)
        return 1

    print("Vehicle Info:")
    for item in vehicle_info:
        if item.get("Variable") and item.get("Value"):
            print(f"{item['Variable']}:{item['Value']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
