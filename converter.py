"""Pure-Python CSV <-> JSON converter and validator.

Implements RFC 4180 CSV parsing/serialization and RFC 8259 JSON parsing/
serialization from scratch without using Python's ``csv``, ``json``, or any
third-party conversion packages.

Constraint: Nested JSON structures (objects or arrays nested inside object
values, or nested arrays) are explicitly rejected with clear error messages.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ConversionError(ValueError):
    """Raised when CSV or JSON validation or conversion fails."""


@dataclass(frozen=True)
class ConversionResult:
    """Result returned by CSV/JSON conversion functions."""

    text: str
    row_count: int
    column_count: int
    headers: list[str]
    rows: list[dict[str, Any]]


# ---------------------------------------------------------------------------
# Pure-Python RFC 8259 JSON Parser (no `json` library)
# ---------------------------------------------------------------------------

class _JsonParser:
    """Recursive-descent RFC 8259 JSON parser with line/column diagnostics."""

    def __init__(self, source: str) -> None:
        self.src = source
        self.n = len(source)
        self.pos = 0
        self.line = 1
        self.col = 1

    def _error(self, message: str) -> ConversionError:
        return ConversionError(f"Invalid JSON at line {self.line}, column {self.col}: {message}")

    def _advance(self, count: int = 1) -> None:
        for _ in range(count):
            if self.pos < self.n:
                ch = self.src[self.pos]
                self.pos += 1
                if ch == "\n":
                    self.line += 1
                    self.col = 1
                else:
                    self.col += 1

    def _peek(self) -> str:
        return self.src[self.pos] if self.pos < self.n else ""

    def _skip_ws(self) -> None:
        while self.pos < self.n and self.src[self.pos] in " \t\r\n":
            self._advance()

    def parse(self) -> Any:
        self._skip_ws()
        if self.pos >= self.n:
            raise ConversionError("JSON input is empty.")
        value = self._parse_value()
        self._skip_ws()
        if self.pos < self.n:
            raise self._error(f"Unexpected trailing character {self.src[self.pos]!r}")
        return value

    def _parse_value(self) -> Any:
        self._skip_ws()
        if self.pos >= self.n:
            raise self._error("Unexpected end of JSON input")

        ch = self.src[self.pos]
        if ch == "{":
            return self._parse_object()
        if ch == "[":
            return self._parse_array()
        if ch == '"':
            return self._parse_string()
        if ch == "t":
            return self._parse_literal("true", True)
        if ch == "f":
            return self._parse_literal("false", False)
        if ch == "n":
            return self._parse_literal("null", None)
        if ch == "-" or ch.isdigit():
            return self._parse_number()
        raise self._error(f"Unexpected character {ch!r}")

    def _parse_literal(self, word: str, result: Any) -> Any:
        if self.src.startswith(word, self.pos):
            self._advance(len(word))
            return result
        raise self._error(f"Expected {word!r}")

    def _parse_string(self) -> str:
        if self._peek() != '"':
            raise self._error("Expected '\"'")
        self._advance()  # opening quote
        chars: list[str] = []

        while self.pos < self.n:
            ch = self.src[self.pos]
            if ch == '"':
                self._advance()
                return "".join(chars)
            if ord(ch) < 0x20:
                raise self._error("Unescaped control character inside string")
            if ch == "\\":
                self._advance()
                if self.pos >= self.n:
                    raise self._error("Unterminated escape sequence in string")
                esc = self.src[self.pos]
                self._advance()
                simple_escapes = {
                    '"': '"',
                    "\\": "\\",
                    "/": "/",
                    "b": "\b",
                    "f": "\f",
                    "n": "\n",
                    "r": "\r",
                    "t": "\t",
                }
                if esc in simple_escapes:
                    chars.append(simple_escapes[esc])
                elif esc == "u":
                    code_unit = self._read_hex4()
                    # Handle UTF-16 surrogate pairs
                    if 0xD800 <= code_unit <= 0xDBFF:
                        if self.src.startswith("\\u", self.pos):
                            self._advance(2)
                            low_unit = self._read_hex4()
                            if 0xDC00 <= low_unit <= 0xDFFF:
                                codepoint = 0x10000 + ((code_unit - 0xD800) << 10) + (low_unit - 0xDC00)
                                chars.append(chr(codepoint))
                            else:
                                raise self._error("Invalid low surrogate in \\uXXXX escape")
                        else:
                            raise self._error("Unpaired high surrogate in \\uXXXX escape")
                    elif 0xDC00 <= code_unit <= 0xDFFF:
                        raise self._error("Unexpected low surrogate in \\uXXXX escape")
                    else:
                        chars.append(chr(code_unit))
                else:
                    raise self._error(f"Invalid escape sequence '\\{esc}'")
            else:
                chars.append(ch)
                self._advance()

        raise self._error("Unterminated string literal")

    def _read_hex4(self) -> int:
        if self.pos + 4 > self.n:
            raise self._error("Incomplete \\uXXXX unicode escape")
        hex_str = self.src[self.pos : self.pos + 4]
        for h in hex_str:
            if h not in "0123456789abcdefABCDEF":
                raise self._error(f"Invalid hex digit {h!r} in \\uXXXX escape")
        self._advance(4)
        return int(hex_str, 16)

    def _parse_number(self) -> int | float:
        start = self.pos
        if self._peek() == "-":
            self._advance()

        if self.pos >= self.n:
            raise self._error("Invalid number")

        if self._peek() == "0":
            self._advance()
            if self.pos < self.n and self._peek().isdigit():
                raise self._error("Leading zeros are not allowed in JSON numbers")
        elif self._peek().isdigit():
            while self.pos < self.n and self._peek().isdigit():
                self._advance()
        else:
            raise self._error("Expected digit in number")

        is_float = False
        if self.pos < self.n and self._peek() == ".":
            is_float = True
            self._advance()
            if self.pos >= self.n or not self._peek().isdigit():
                raise self._error("Expected digit after decimal point")
            while self.pos < self.n and self._peek().isdigit():
                self._advance()

        if self.pos < self.n and self._peek() in "eE":
            is_float = True
            self._advance()
            if self.pos < self.n and self._peek() in "+-":
                self._advance()
            if self.pos >= self.n or not self._peek().isdigit():
                raise self._error("Expected digit in exponent")
            while self.pos < self.n and self._peek().isdigit():
                self._advance()

        raw = self.src[start : self.pos]
        return float(raw) if is_float else int(raw)

    def _parse_object(self) -> dict[str, Any]:
        self._advance()  # '{'
        self._skip_ws()
        obj: dict[str, Any] = {}
        if self._peek() == "}":
            self._advance()
            return obj

        while True:
            self._skip_ws()
            if self._peek() != '"':
                raise self._error("Expected string key in object")
            key = self._parse_string()
            self._skip_ws()
            if self._peek() != ":":
                raise self._error("Expected ':' after object key")
            self._advance()
            value = self._parse_value()
            obj[key] = value
            self._skip_ws()
            ch = self._peek()
            if ch == "}":
                self._advance()
                return obj
            if ch == ",":
                self._advance()
                self._skip_ws()
                if self._peek() == "}":
                    raise self._error("Trailing comma is not allowed in JSON")
                continue
            raise self._error("Expected ',' or '}' in object")

    def _parse_array(self) -> list[Any]:
        self._advance()  # '['
        self._skip_ws()
        arr: list[Any] = []
        if self._peek() == "]":
            self._advance()
            return arr

        while True:
            value = self._parse_value()
            arr.append(value)
            self._skip_ws()
            ch = self._peek()
            if ch == "]":
                self._advance()
                return arr
            if ch == ",":
                self._advance()
                self._skip_ws()
                if self._peek() == "]":
                    raise self._error("Trailing comma is not allowed in JSON")
                continue
            raise self._error("Expected ',' or ']' in array")


def parse_json(text: str) -> list[dict[str, Any]]:
    """Parse JSON text and validate that it represents flat (non-nested) records.

    Accepted top-level structures:
      - A single JSON object with primitive values: ``{"a": 1, "b": "x"}``
      - A non-empty JSON array of flat objects: ``[{"a": 1}, {"a": 2}]``
    """
    if not text or not text.strip():
        raise ConversionError("JSON input is empty. Please enter valid JSON data.")

    parsed = _JsonParser(text).parse()

    if isinstance(parsed, dict):
        _validate_flat_object(parsed, row_index=1)
        return [parsed]

    if isinstance(parsed, list):
        if not parsed:
            raise ConversionError("JSON array is empty. Provide at least one object.")
        rows: list[dict[str, Any]] = []
        for idx, item in enumerate(parsed, start=1):
            if not isinstance(item, dict):
                raise ConversionError(
                    f"Nested or non-object item at index {idx - 1}: expected a JSON object, "
                    f"got {_type_label(item)}."
                )
            _validate_flat_object(item, row_index=idx)
            rows.append(item)
        return rows

    raise ConversionError(
        f"Top-level JSON must be an object or an array of objects, got {_type_label(parsed)}."
    )


def _type_label(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return type(value).__name__


def _validate_flat_object(obj: dict[str, Any], row_index: int) -> None:
    """Reject nested objects or arrays inside a record."""
    if not obj:
        raise ConversionError(f"JSON object at row {row_index} is empty.")
    for key, val in obj.items():
        if isinstance(val, (dict, list)):
            raise ConversionError(
                f"Nested JSON structures are not supported "
                f"(found nested {_type_label(val)} at row {row_index}, key {key!r})."
            )


# ---------------------------------------------------------------------------
# Pure-Python RFC 8259 JSON Serializer (no `json` library)
# ---------------------------------------------------------------------------

def _escape_json_string(value: str) -> str:
    out: list[str] = ['"']
    escapes = {
        '"': '\\"',
        "\\": "\\\\",
        "\b": "\\b",
        "\f": "\\f",
        "\n": "\\n",
        "\r": "\\r",
        "\t": "\\t",
    }
    for ch in value:
        if ch in escapes:
            out.append(escapes[ch])
        elif ord(ch) < 0x20:
            out.append(f"\\u{ord(ch):04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _serialize_json_primitive(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return _escape_json_string(value)
    raise ConversionError(f"Unsupported value type for JSON serialization: {type(value).__name__}")


def format_json(rows: list[dict[str, Any]], indent: int | None = 2) -> str:
    """Serialize a list of flat dicts to JSON text without using the stdlib json module."""
    if indent is None or indent <= 0:
        # Compact single-line format
        items = []
        for row in rows:
            pairs = [f"{_escape_json_string(str(k))}:{_serialize_json_primitive(v)}" for k, v in row.items()]
            items.append("{" + ",".join(pairs) + "}")
        return "[" + ",".join(items) + "]"

    pad_obj = " " * indent
    pad_field = " " * (indent * 2)
    if not rows:
        return "[]"

    obj_blocks: list[str] = []
    for row in rows:
        if not row:
            obj_blocks.append(f"{pad_obj}{{}}")
            continue
        field_lines = [
            f"{pad_field}{_escape_json_string(str(k))}: {_serialize_json_primitive(v)}"
            for k, v in row.items()
        ]
        obj_blocks.append(f"{pad_obj}{{\n" + ",\n".join(field_lines) + f"\n{pad_obj}}}")

    return "[\n" + ",\n".join(obj_blocks) + "\n]"


# ---------------------------------------------------------------------------
# Pure-Python RFC 4180 CSV Parser & Serializer (no `csv` library)
# ---------------------------------------------------------------------------

def parse_csv(text: str, delimiter: str = ",") -> tuple[list[str], list[list[str]]]:
    """Parse CSV text according to RFC 4180 without using Python's ``csv`` module.

    Validates:
      - Non-empty input
      - Unclosed double-quoted fields
      - Stray characters after a closing quote
      - Non-empty header names & duplicate header detection
      - Consistent column counts across all data rows
    """
    if len(delimiter) != 1 or delimiter in {'"', "\r", "\n"}:
        raise ConversionError(f"Invalid CSV delimiter: {delimiter!r}")

    if not text or not text.strip():
        raise ConversionError("CSV input is empty. Please enter valid CSV data.")

    # Strip UTF-8 BOM if present and normalize CRLF / lone CR to LF
    cleaned = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")

    records: list[list[str]] = []
    current_row: list[str] = []
    current_field: list[str] = []
    in_quotes = False
    field_just_closed = False
    field_started = False
    line_num = 1
    quote_open_line = 1

    i = 0
    length = len(cleaned)
    while i < length:
        ch = cleaned[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < length and cleaned[i + 1] == '"':
                    current_field.append('"')
                    i += 2
                    continue
                in_quotes = False
                field_just_closed = True
                i += 1
                continue
            if ch == "\n":
                line_num += 1
            current_field.append(ch)
            i += 1
            continue

        # Not inside quotes
        if ch == '"':
            if field_started and not field_just_closed:
                raise ConversionError(
                    f"Invalid CSV at line {line_num}: unexpected quote inside unquoted field."
                )
            if field_just_closed:
                raise ConversionError(
                    f"Invalid CSV at line {line_num}: unexpected quote after closing quote."
                )
            in_quotes = True
            field_started = True
            quote_open_line = line_num
            i += 1
            continue

        if ch == delimiter:
            current_row.append("".join(current_field))
            current_field = []
            field_just_closed = False
            field_started = False
            i += 1
            continue

        if ch == "\n":
            # Ignore a trailing empty line at the end of file/input
            if current_row or current_field or field_started:
                current_row.append("".join(current_field))
                records.append(current_row)
            current_row = []
            current_field = []
            field_just_closed = False
            field_started = False
            line_num += 1
            i += 1
            continue

        if field_just_closed:
            raise ConversionError(
                f"Invalid CSV at line {line_num}: unexpected character {ch!r} after closing quote."
            )

        field_started = True
        current_field.append(ch)
        i += 1

    if in_quotes:
        raise ConversionError(
            f"Invalid CSV: unclosed quoted field starting at line {quote_open_line}."
        )

    if current_row or current_field or field_started:
        current_row.append("".join(current_field))
        records.append(current_row)

    if not records:
        raise ConversionError("CSV input is empty. Please enter valid CSV data.")

    headers = [h.strip() for h in records[0]]
    if not headers or all(h == "" for h in headers):
        raise ConversionError("Invalid CSV: header row cannot be empty.")

    seen_headers: set[str] = set()
    for idx, header in enumerate(headers, start=1):
        if header == "":
            raise ConversionError(f"Invalid CSV: header column {idx} is empty.")
        if header in seen_headers:
            raise ConversionError(f"Invalid CSV: duplicate header column {header!r}.")
        seen_headers.add(header)

    data_rows = records[1:]
    if not data_rows:
        raise ConversionError("Invalid CSV: at least one data row is required below the header row.")

    expected_cols = len(headers)
    for row_idx, row in enumerate(data_rows, start=2):
        if len(row) != expected_cols:
            raise ConversionError(
                f"Invalid CSV at row {row_idx}: expected {expected_cols} column(s) "
                f"matching headers, but found {len(row)}."
            )

    return headers, data_rows


def _infer_csv_value(raw: str) -> Any:
    """Convert raw CSV string token into JSON primitive when infer_types is enabled."""
    trimmed = raw.strip()
    if trimmed == "":
        return ""
    lower = trimmed.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if lower == "null":
        return None

    # Avoid mangling identifiers with leading zeros like "00123" or "-00123"
    signless = trimmed[1:] if trimmed[0] in "+-" else trimmed
    if signless.isdigit():
        if len(signless) > 1 and signless.startswith("0"):
            return raw
        if trimmed[0] == "+":
            return raw
        return int(trimmed)

    # Check float format strictly (digits with decimal or exponent, no leading zeros like 00.5)
    try:
        if any(c in trimmed for c in (".", "e", "E")):
            if trimmed[0] == "+":
                return raw
            # Reject NaN / Inf strings from becoming invalid JSON
            if lower in {"nan", "inf", "-inf", "+inf", "infinity", "-infinity"}:
                return raw
            num = float(trimmed)
            if num == float("inf") or num == float("-inf"):
                return raw
            return num
    except ValueError:
        pass

    return raw


def format_csv_cell(value: Any, delimiter: str = ",") -> str:
    """Format a single primitive cell value for RFC 4180 CSV output."""
    if value is None:
        text = ""
    elif isinstance(value, bool):
        text = "true" if value else "false"
    else:
        text = str(value)

    needs_quotes = (
        delimiter in text
        or '"' in text
        or "\n" in text
        or "\r" in text
        or (len(text) > 0 and (text[0] == " " or text[-1] == " "))
    )
    if needs_quotes:
        return '"' + text.replace('"', '""') + '"'
    return text


def format_csv(headers: list[str], rows: list[dict[str, Any]], delimiter: str = ",") -> str:
    """Serialize headers and flat row dicts into CSV text without using ``csv``."""
    lines = [delimiter.join(format_csv_cell(h, delimiter) for h in headers)]
    for row in rows:
        cells = [format_csv_cell(row.get(h, ""), delimiter) for h in headers]
        lines.append(delimiter.join(cells))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# High-Level Public Conversion APIs
# ---------------------------------------------------------------------------

def csv_to_json(
    csv_text: str,
    *,
    delimiter: str = ",",
    infer_types: bool = True,
    indent: int | None = 2,
) -> ConversionResult:
    """Validate CSV text and convert it into formatted JSON text."""
    headers, raw_rows = parse_csv(csv_text, delimiter=delimiter)
    dict_rows: list[dict[str, Any]] = []
    for raw_row in raw_rows:
        record: dict[str, Any] = {}
        for header, cell in zip(headers, raw_row):
            record[header] = _infer_csv_value(cell) if infer_types else cell
        dict_rows.append(record)

    json_text = format_json(dict_rows, indent=indent)
    return ConversionResult(
        text=json_text,
        row_count=len(dict_rows),
        column_count=len(headers),
        headers=headers,
        rows=dict_rows,
    )


def json_to_csv(
    json_text: str,
    *,
    delimiter: str = ",",
) -> ConversionResult:
    """Validate flat JSON text and convert it into RFC 4180 CSV text."""
    rows = parse_json(json_text)
    headers: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                headers.append(key)

    csv_text = format_csv(headers, rows, delimiter=delimiter)
    return ConversionResult(
        text=csv_text,
        row_count=len(rows),
        column_count=len(headers),
        headers=headers,
        rows=rows,
    )


def prettify_json(json_text: str, indent: int | None = 2) -> str:
    """Validate flat JSON and return formatted (or minified) JSON text."""
    rows = parse_json(json_text)
    return format_json(rows, indent=indent)
