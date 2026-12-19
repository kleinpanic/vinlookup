# VIN Lookup Tool

[![CI](https://github.com/kleinpanic/vinlookup/actions/workflows/ci.yml/badge.svg)](https://github.com/kleinpanic/vinlookup/actions/workflows/ci.yml)

A simple Python script that retrieves vehicle information for a VIN (Vehicle Identification Number) using the [NHTSA vPIC API](https://vpic.nhtsa.dot.gov/api/).

## Features
- Decodes a VIN with the NHTSA `DecodeVin` endpoint and prints every field that has a value.
- Checks the VIN before calling the API: it must be 17 characters, digits and letters other than I, O and Q (lowercase input is upper-cased).
- Warns (without stopping) when the 9th-character check digit doesn't match. The check digit is only mandatory on North American vehicles, so a mismatch may just mean a non-US VIN or a typo.
- Clear error messages when the API can't be reached, times out (15 s), returns an HTTP error or returns no results. The script exits with status 1 on any error.

## Requirements
- Python 3.9 or newer
- [`requests`](https://pypi.org/project/requests/)

```sh
pip install -r requirements.txt
```

## Usage
Run the script and enter a VIN when prompted:
```sh
python vin_lookup.py
```

Each decoded field is printed as `Variable:Value`. Example (output trimmed):
```
Enter the VIN: 1HGCM82633A004352
Vehicle Info:
Make:HONDA
Model:Accord
Model Year:2003
Body Class:Coupe
...
```

## Development
```sh
pip install -r requirements.txt -r requirements-dev.txt ruff
ruff check . && ruff format --check .
pytest
```
The tests mock the HTTP call, so they run offline. CI runs ruff and pytest on every push to `main` and on pull requests.

## Project Structure
```
.
├── vin_lookup.py          # Main script
├── tests/                 # Offline pytest suite
├── requirements.txt       # Runtime dependency (requests)
├── requirements-dev.txt   # Test dependency (pytest)
├── pyproject.toml         # Ruff and pytest settings
├── README.md
└── LICENSE                # MIT License
```

## API Information
The script calls `https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVin/<VIN>?format=json`, a free public API that needs no key.

## License
This project is licensed under the MIT License. See [LICENSE](LICENSE).
