"""Command-line interface for pure-Python CSV2JSON and JSON2CSV conversions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from converter import ConversionError, csv_to_json, json_to_csv
from file_ops import FileOperationError, read_text_file, write_text_file


def _resolve_delimiter(raw: str) -> str:
    if raw == "\\t":
        return "\t"
    return raw


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csv2json",
        description="Pure-Python CSV <-> JSON converter (no csv/json libraries used).",
    )
    parser.add_argument(
        "mode",
        choices=["csv2json", "json2csv"],
        help="Conversion direction.",
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Input file path, or '-' to read from stdin.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="",
        help="Optional output file path (prints to stdout if omitted).",
    )
    parser.add_argument(
        "-d",
        "--delimiter",
        default=",",
        help="CSV delimiter character (default: ','; use '\\t' for tab).",
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON indentation spaces; 0 for minified (default: 2).",
    )
    parser.add_argument(
        "--no-infer",
        action="store_true",
        help="Keep all CSV values as strings instead of inferring numbers/booleans/null.",
    )
    return parser


def run_cli(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.input == "-":
            raw_text = sys.stdin.read()
        else:
            kind = "CSV" if args.mode == "csv2json" else "JSON"
            raw_text = read_text_file(args.input, kind)

        delimiter = _resolve_delimiter(args.delimiter)
        if args.mode == "csv2json":
            indent = None if args.indent <= 0 else args.indent
            result = csv_to_json(
                raw_text,
                delimiter=delimiter,
                infer_types=not args.no_infer,
                indent=indent,
            )
            out_kind = "JSON"
        else:
            result = json_to_csv(raw_text, delimiter=delimiter)
            out_kind = "CSV"

        if args.output:
            saved: Path = write_text_file(args.output, result.text, out_kind)
            print(
                f"Converted {result.row_count} row(s), {result.column_count} column(s) -> {saved}",
                file=sys.stderr,
            )
        else:
            print(result.text)
        return 0
    except (ConversionError, FileOperationError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(run_cli())
