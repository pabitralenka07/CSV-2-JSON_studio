# CSV-2-JSON Studio

A bidirectional **CSV ↔ JSON** desktop application and CLI built entirely in pure Python — implementing both RFC 4180 CSV and RFC 8259 JSON parsers/serializers from scratch **without** using Python's `csv`, `json`, or third-party conversion libraries.

## Features

### Core User Stories
- **CSV → JSON**: Paste CSV into the CSV editor, click **Convert to JSON →** to validate and output formatted JSON.
- **JSON → CSV**: Paste flat JSON (a single object or array of flat objects) into the JSON editor, click **← Convert to CSV** to validate and convert.
- **Validation & Warnings**: Clear inline warning banners when either box is empty, CSV has malformed quotes or mismatched column counts, JSON has syntax errors (with exact line/column), or JSON contains unsupported nested objects/arrays.
- **Clear Both Editors**: Click **Clear** (or `Cmd/Ctrl+K`) to reset both editors, table preview, and warnings.

### Bonus Local File Features
- **CSV File Bar**: Enter a local path (or click **Browse...**), click **Open CSV** (warns if file not found), and click **Save CSV** to write back to the path in the same text box (warns if CSV box is empty or save fails).
- **JSON File Bar**: Enter a local path (or click **Browse...**), click **Open JSON** (warns if file not found), and click **Save JSON** to write back to the path in the same text box (warns if JSON box is empty or save fails).

### Extra Power Features
- **Interactive Table Preview**: Inspect parsed records in a sortable spreadsheet-style table tab.
- **Custom Delimiters**: Supports Comma (`,`), Semicolon (`;`), Tab (`\t`), and Pipe (`|`).
- **Smart Type Inference**: Optional toggle when converting CSV → JSON to infer integers, floats, booleans (`true`/`false`), and `null` while preserving zero-padded IDs like `"00123"` as strings.
- **JSON Formatting & Minification**: One-click **Format**, **Minify**, and indentation selector (`2 spaces`, `4 spaces`, `Minified`).
- **Dark & Light Themes**, **Copy to Clipboard**, **Sample Data Loader**, **Live Cursor & Character Counts**, and **CLI Mode**.

## Project Structure

- `converter.py` — Pure-Python RFC 8259 JSON & RFC 4180 CSV parsers, validators, and serializers
- `file_ops.py` — Safe UTF-8 / UTF-8-BOM local file open and save helpers
- `app.py` — Tkinter desktop GUI application
- `cli.py` — Command-line interface (`csv2json` / `json2csv`)
- `main.py` — Unified launcher (GUI by default, `--cli` for CLI mode)
- `tests/test_converter.py` — Unit test suite (`unittest`)

## Usage

### Launch Desktop GUI
```bash
python3 main.py
```

### Run via CLI
```bash
# Convert CSV file to JSON file
python3 main.py --cli csv2json -i input.csv -o output.json

# Convert JSON file to CSV (stdout)
python3 main.py --cli json2csv -i input.json

# Read from stdin with semicolon delimiter and minified JSON
cat data.csv | python3 main.py --cli csv2json -i - -d ';' --indent 0
```

### Run Tests
```bash
python3 -m unittest discover -s tests -v
```
