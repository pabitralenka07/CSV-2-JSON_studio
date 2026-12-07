"""Comprehensive unit tests for pure-Python CSV2JSON & JSON2CSV."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from cli import run_cli
from converter import (
    ConversionError,
    csv_to_json,
    format_json,
    json_to_csv,
    parse_csv,
    parse_json,
    prettify_json,
)
from file_ops import FileOperationError, read_text_file, write_text_file


class TestNoForbiddenImports(unittest.TestCase):
    """Ensure converter.py does not import csv, json, or pandas."""

    def test_converter_uses_zero_conversion_libraries(self) -> None:
        source = Path(__file__).resolve().parent.parent / "converter.py"
        text = source.read_text(encoding="utf-8")
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith(("import ", "from ")):
                self.assertNotIn("import csv", stripped)
                self.assertNotIn("import json", stripped)
                self.assertNotIn("pandas", stripped)


class TestJsonParserAndConverter(unittest.TestCase):
    def test_valid_array_of_flat_objects(self) -> None:
        raw = '[{"id": 1, "name": "Alice", "active": true, "note": null}]'
        result = json_to_csv(raw)
        self.assertEqual(result.row_count, 1)
        self.assertEqual(result.column_count, 4)
        self.assertEqual(result.headers, ["id", "name", "active", "note"])
        self.assertEqual(result.text, "id,name,active,note\n1,Alice,true,")

    def test_single_flat_object_supported(self) -> None:
        raw = '{"city": "Tokyo", "pop": 13960000}'
        result = json_to_csv(raw)
        self.assertEqual(result.row_count, 1)
        self.assertEqual(result.text, "city,pop\nTokyo,13960000")

    def test_heterogeneous_keys_merged_in_order(self) -> None:
        raw = '[{"a": 1, "b": "x"}, {"b": "y", "c": false}]'
        result = json_to_csv(raw)
        self.assertEqual(result.headers, ["a", "b", "c"])
        self.assertEqual(result.text, "a,b,c\n1,x,\n,y,false")

    def test_string_escapes_and_unicode_surrogate_pair(self) -> None:
        raw = r'[{"msg": "Line1\nLine2\t\"quoted\"\\slash", "emoji": "\uD83D\uDE00"}]'
        rows = parse_json(raw)
        self.assertEqual(rows[0]["msg"], 'Line1\nLine2\t"quoted"\\slash')
        self.assertEqual(rows[0]["emoji"], "😀")

    def test_nested_object_rejected(self) -> None:
        raw = '[{"name": "Alice", "address": {"city": "NYC"}}]'
        with self.assertRaises(ConversionError) as ctx:
            json_to_csv(raw)
        self.assertIn("Nested JSON structures are not supported", str(ctx.exception))

    def test_nested_array_rejected(self) -> None:
        raw = '[{"name": "Alice", "tags": ["dev", "py"]}]'
        with self.assertRaises(ConversionError) as ctx:
            json_to_csv(raw)
        self.assertIn("Nested JSON structures are not supported", str(ctx.exception))

    def test_empty_json_rejected(self) -> None:
        with self.assertRaises(ConversionError):
            json_to_csv("   ")

    def test_malformed_json_reports_line_and_column(self) -> None:
        raw = '[\n  {"a": 1,}\n]'
        with self.assertRaises(ConversionError) as ctx:
            json_to_csv(raw)
        self.assertIn("line 2", str(ctx.exception))

    def test_prettify_and_minify_json(self) -> None:
        raw = '[{"a":1,"b":"hi"}]'
        pretty = prettify_json(raw, indent=2)
        self.assertIn("\n", pretty)
        minified = prettify_json(pretty, indent=None)
        self.assertEqual(minified, raw)


class TestCsvParserAndConverter(unittest.TestCase):
    def test_basic_csv_to_json_with_type_inference(self) -> None:
        csv_data = "id,name,active,score,note\n1,Alice,true,98.5,null\n007,Bob,false,-12,hello\n"
        result = csv_to_json(csv_data)
        self.assertEqual(result.row_count, 2)
        self.assertEqual(result.column_count, 5)
        self.assertEqual(result.rows[0], {"id": 1, "name": "Alice", "active": True, "score": 98.5, "note": None})
        # Leading-zero ID "007" stays string
        self.assertEqual(result.rows[1]["id"], "007")
        self.assertEqual(result.rows[1]["score"], -12)

    def test_csv_without_type_inference(self) -> None:
        csv_data = "id,active\n1,true"
        result = csv_to_json(csv_data, infer_types=False)
        self.assertEqual(result.rows[0], {"id": "1", "active": "true"})

    def test_rfc4180_quotes_escaped_quotes_and_embedded_newlines(self) -> None:
        csv_data = 'name,bio\r\n"Smith, ""Bob""","Line 1\nLine 2"\r\n'
        headers, rows = parse_csv(csv_data)
        self.assertEqual(headers, ["name", "bio"])
        self.assertEqual(rows, [['Smith, "Bob"', "Line 1\nLine 2"]])

    def test_custom_semicolon_delimiter(self) -> None:
        csv_data = "a;b;c\n1;2;3"
        result = csv_to_json(csv_data, delimiter=";")
        self.assertEqual(result.rows, [{"a": 1, "b": 2, "c": 3}])

    def test_round_trip_csv_json_csv(self) -> None:
        original_csv = 'id,name,quote\n1,"Alice, A.","She said ""hi"""\n2,Bob,plain'
        as_json = csv_to_json(original_csv)
        back_to_csv = json_to_csv(as_json.text)
        self.assertEqual(back_to_csv.text, original_csv)

    def test_empty_csv_rejected(self) -> None:
        with self.assertRaises(ConversionError):
            csv_to_json("")

    def test_unclosed_quote_rejected(self) -> None:
        with self.assertRaises(ConversionError) as ctx:
            csv_to_json('a,b\n1,"unclosed')
        self.assertIn("unclosed quoted field", str(ctx.exception))

    def test_column_mismatch_rejected(self) -> None:
        with self.assertRaises(ConversionError) as ctx:
            csv_to_json("a,b,c\n1,2")
        self.assertIn("expected 3 column(s)", str(ctx.exception))

    def test_duplicate_header_rejected(self) -> None:
        with self.assertRaises(ConversionError) as ctx:
            csv_to_json("a,a\n1,2")
        self.assertIn("duplicate header", str(ctx.exception))

    def test_header_only_csv_rejected(self) -> None:
        with self.assertRaises(ConversionError):
            csv_to_json("a,b,c\n")


class TestFileOpsAndCli(unittest.TestCase):
    def test_open_missing_file_raises(self) -> None:
        with self.assertRaises(FileOperationError) as ctx:
            read_text_file("/nonexistent/path/data.csv", "CSV")
        self.assertIn("CSV file not found", str(ctx.exception))

    def test_save_empty_content_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = os.path.join(tmpdir, "out.json")
            with self.assertRaises(FileOperationError) as ctx:
                write_text_file(target, "   ", "JSON")
            self.assertIn("text box is empty", str(ctx.exception))

    def test_cli_round_trip_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "people.csv"
            json_path = Path(tmpdir) / "people.json"
            csv_out = Path(tmpdir) / "people_roundtrip.csv"

            csv_path.write_text("name,age\nAlice,30\nBob,25", encoding="utf-8")

            rc1 = run_cli(["csv2json", "-i", str(csv_path), "-o", str(json_path)])
            self.assertEqual(rc1, 0)
            self.assertTrue(json_path.exists())

            rc2 = run_cli(["json2csv", "-i", str(json_path), "-o", str(csv_out)])
            self.assertEqual(rc2, 0)
            self.assertEqual(csv_out.read_text(encoding="utf-8"), "name,age\nAlice,30\nBob,25")


class TestGuiSmoke(unittest.TestCase):
    def test_gui_controller_actions(self) -> None:
        import tkinter as tk
        from app import Csv2JsonApp

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
            return

        root.withdraw()
        try:
            gui = Csv2JsonApp(root)

            # Empty CSV warning
            gui.on_convert_to_json()
            self.assertIn("empty", gui.banner_msg_var.get().lower())

            # Load sample -> converts CSV to JSON and populates table
            gui.on_load_sample()
            self.assertTrue(gui._get_text(gui.json_text).strip().startswith("["))
            self.assertEqual(len(gui.tree.get_children()), 4)

            # Clear clears both boxes
            gui.on_clear()
            self.assertEqual(gui._get_text(gui.csv_text), "")
            self.assertEqual(gui._get_text(gui.json_text), "")

            # Nested JSON warning
            gui._set_text(gui.json_text, '[{"a": {"nested": 1}}]', "json")
            gui.on_convert_to_csv()
            self.assertIn("nested", gui.banner_msg_var.get().lower())

            # File not found warning
            gui.csv_path_var.set("/nonexistent/file.csv")
            gui.on_open_csv()
            self.assertIn("not found", gui.banner_msg_var.get().lower())
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
