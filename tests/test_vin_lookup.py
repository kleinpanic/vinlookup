"""Offline tests for vin_lookup; the HTTP call is always mocked."""

from unittest import mock

import pytest
import requests

import vin_lookup

VALID_VIN = "1HGCM82633A004352"


def fake_response(status=200, payload=None, json_error=False):
    resp = mock.Mock()
    resp.status_code = status
    if json_error:
        resp.json.side_effect = ValueError("bad json")
    else:
        resp.json.return_value = payload
    return resp


@pytest.mark.parametrize(
    "vin",
    ["", "1HGCM82633A00435", "1HGCM82633A0043521", "1HGCM82633A00435I", "1hgcm82633a004352"],
)
def test_validate_vin_rejects_bad_input(vin):
    assert vin_lookup.validate_vin(vin) is not None


def test_validate_vin_accepts_good_vin():
    assert vin_lookup.validate_vin(VALID_VIN) is None


def test_check_digit():
    assert vin_lookup.check_digit_ok(VALID_VIN)
    assert vin_lookup.check_digit_ok("11111111111111111")
    assert not vin_lookup.check_digit_ok("1HGCM82634A004352")


def test_success_returns_results():
    rows = [{"Variable": "Make", "Value": "HONDA"}]
    with mock.patch.object(
        vin_lookup.requests, "get", return_value=fake_response(payload={"Results": rows})
    ) as get:
        assert vin_lookup.get_vehicle_info_by_vin(VALID_VIN) == rows
    url = get.call_args.args[0]
    assert VALID_VIN in url and url.endswith("format=json")
    assert get.call_args.kwargs["timeout"] == vin_lookup.TIMEOUT_SECONDS


def test_empty_results():
    with mock.patch.object(
        vin_lookup.requests, "get", return_value=fake_response(payload={"Results": []})
    ):
        assert vin_lookup.get_vehicle_info_by_vin(VALID_VIN) == {"error": "No results found"}


def test_http_error_status():
    with mock.patch.object(vin_lookup.requests, "get", return_value=fake_response(status=503)):
        result = vin_lookup.get_vehicle_info_by_vin(VALID_VIN)
    assert "503" in result["error"]


def test_invalid_json():
    with mock.patch.object(vin_lookup.requests, "get", return_value=fake_response(json_error=True)):
        assert "JSON" in vin_lookup.get_vehicle_info_by_vin(VALID_VIN)["error"]


@pytest.mark.parametrize(
    "exc", [requests.ConnectionError(), requests.Timeout(), requests.RequestException("boom")]
)
def test_network_failures_return_error(exc):
    with mock.patch.object(vin_lookup.requests, "get", side_effect=exc):
        result = vin_lookup.get_vehicle_info_by_vin(VALID_VIN)
    assert isinstance(result, dict) and result["error"]


def test_main_prints_results(monkeypatch, capsys):
    rows = [
        {"Variable": "Make", "Value": "HONDA"},
        {"Variable": "Model", "Value": "Accord"},
        {"Variable": "Trim", "Value": None},
    ]
    monkeypatch.setattr("builtins.input", lambda _: VALID_VIN.lower())
    with mock.patch.object(
        vin_lookup.requests, "get", return_value=fake_response(payload={"Results": rows})
    ):
        assert vin_lookup.main() == 0
    out = capsys.readouterr().out
    assert "Vehicle Info:" in out
    assert "Make:HONDA" in out and "Model:Accord" in out
    assert "Trim" not in out


def test_main_rejects_bad_vin_without_network(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "123")
    with mock.patch.object(vin_lookup.requests, "get") as get:
        assert vin_lookup.main() == 1
    get.assert_not_called()
    assert "17 characters" in capsys.readouterr().err


def test_main_reports_network_error(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: VALID_VIN)
    with mock.patch.object(vin_lookup.requests, "get", side_effect=requests.ConnectionError()):
        assert vin_lookup.main() == 1
    assert "Could not reach" in capsys.readouterr().err


def test_main_warns_on_bad_check_digit(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _: "1HGCM82634A004352")
    rows = [{"Variable": "Make", "Value": "HONDA"}]
    with mock.patch.object(
        vin_lookup.requests, "get", return_value=fake_response(payload={"Results": rows})
    ):
        assert vin_lookup.main() == 0
    assert "check digit" in capsys.readouterr().err
