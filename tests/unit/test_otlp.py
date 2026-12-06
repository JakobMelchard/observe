"""Mapping OTLP JSON spans and log records onto ErrorEvent."""

from typing import Any

from observe.receiver.otlp import log_to_error, otlp_to_errors, span_to_error


def attr(key: str, value: dict[str, Any]) -> dict[str, Any]:
    return {"key": key, "value": value}


class TestSpanToError:
    def test_maps_the_span_fields_and_attributes(self) -> None:
        event = span_to_error(
            {
                "name": "GET /x",
                "startTimeUnixNano": "1700000000000000000",
                "traceId": "t",
                "spanId": "s",
                "attributes": [
                    attr("level", {"stringValue": "warning"}),
                    attr("http.status_code", {"intValue": "500"}),
                    attr("ratio", {"doubleValue": 0.5}),
                    attr("cached", {"boolValue": False}),
                ],
            }
        )
        assert event.message == "GET /x"
        assert event.level == "warning"
        assert event.timestamp == "1700000000000000000"
        assert (event.trace_id, event.span_id) == ("t", "s")
        assert event.context == {"http.status_code": 500, "ratio": 0.5, "cached": False}

    def test_defaults_for_a_bare_span(self) -> None:
        event = span_to_error({})
        assert event.message == "otel span"
        assert event.level == "error"
        assert event.timestamp == ""
        assert event.context == {}


class TestLogToError:
    def test_maps_a_string_body_severity_and_attributes(self) -> None:
        event = log_to_error(
            {
                "timeUnixNano": "1700000000000000000",
                "body": {"stringValue": "boom"},
                "attributes": [
                    attr("severity", {"stringValue": "fatal"}),
                    attr("retry", {"intValue": "2"}),
                ],
            }
        )
        assert event.message == "boom"
        assert event.level == "fatal"
        assert event.timestamp == "1700000000000000000"
        assert event.context == {"retry": 2}

    def test_json_and_plain_bodies_are_read(self) -> None:
        assert log_to_error({"body": {"jsonValue": "boom"}}).message == "boom"
        assert log_to_error({"body": "boom"}).message == "boom"

    def test_a_log_without_a_body_gets_a_default(self) -> None:
        event = log_to_error({})
        assert event.message == "otel log"
        assert event.level == "error"
        assert event.timestamp == ""


def test_otlp_to_errors_yields_spans_and_logs() -> None:
    payload = {
        "resourceSpans": [{"scopeSpans": [{"spans": [{"name": "span"}]}]}],
        "resourceLogs": [{"scopeLogs": [{"logRecords": [{"body": {"stringValue": "log"}}]}]}],
    }
    assert [event.message for event in otlp_to_errors(payload)] == ["span", "log"]
