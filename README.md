<div align="center">

# 🚀 CSV-2-JSON Studio

**A pure-Python bidirectional CSV ↔ JSON desktop app and CLI — built from scratch with zero conversion libraries.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Tkinter](https://img.shields.io/badge/GUI-Tkinter%20(Stdlib)-2563EB?style=for-the-badge)](https://docs.python.org/3/library/tkinter.html)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero-16A34A?style=for-the-badge)](#%EF%B8%8F-tech-stack)
[![Tests](https://img.shields.io/badge/Tests-24%20Passing%20(unittest)-22C55E?style=for-the-badge)](#-testing)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

</div>

---

## 📑 Table of Contents

- [📖 About the Project](#-about-the-project)
- [✨ Features](#-features)
- [🛠️ Tech Stack](#%EF%B8%8F-tech-stack)
- [📸 Demo](#-demo)
- [📂 Project Structure](#-project-structure)
- [⚙️ Getting Started](#%EF%B8%8F-getting-started)
- [🧪 Testing](#-testing)
- [📡 Usage & API Reference](#-usage--api-reference)
- [🗺️ Roadmap](#%EF%B8%8F-roadmap)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [👤 Author & Acknowledgments](#-author--acknowledgments)

---

## 📖 About the Project

**CSV-2-JSON Studio** converts structured data back and forth between **CSV** (RFC 4180) and **flat JSON** (RFC 8259) through both a native desktop GUI and a command-line interface.

Most converters wrap `csv`, `json`, or `pandas`. This project implements its own recursive-descent JSON parser/serializer and state-machine CSV parser/serializer completely from scratch in pure Python — solving the challenge of strict format validation, helpful line/column error diagnostics, and zero external dependencies while still delivering a practical everyday utility.

> **Constraint:** Nested JSON structures (objects or arrays inside record values) are intentionally rejected with clear error messages so every conversion stays cleanly tabular.

---

## ✨ Features

- 🔄 **Bidirectional Conversion** — Convert CSV → JSON and flat JSON → CSV with one click or from the command line.
- 🧠 **Zero Conversion Libraries** — Hand-written RFC 4180 CSV and RFC 8259 JSON parsers, validators, and serializers in pure Python.
- 🛡️ **Strict Validation & Clear Warnings** — Reports exact line/column numbers for JSON syntax errors, catches unclosed CSV quotes, empty/duplicate headers, and row column mismatches, and rejects nested JSON.
- 📁 **Local File Open & Save** — Enter a path or click **Browse...** to open CSV/JSON files (with UTF-8 BOM support) and save back to the same path field with empty-input and I/O error protection.
- 📊 **Interactive Table Preview** — Inspect parsed rows in a sortable spreadsheet-style table view right inside the app.
- 🔢 **Smart Type Inference** — Optionally convert CSV tokens into JSON numbers, booleans (`true`/`false`), and `null` while preserving zero-padded identifiers like `"007"` as strings.
- 🎛️ **Custom Delimiters & Formatting** — Supports `,`, `;`, `\t` (tab), and `|` delimiters, plus 2-space, 4-space, and minified JSON formatting.
- 🎨 **Dark & Light Themes** — Toggle between dark and light modes, load sample data in one click, copy either panel to clipboard, and use keyboard shortcuts (`Cmd/Ctrl+Enter`, `Cmd/Ctrl+Shift+C`, `Cmd/Ctrl+K`).
- 💻 **CLI Mode** — Scriptable `csv2json` / `json2csv` commands supporting files and `stdin`/`stdout` pipes.

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend (GUI)** | Python `tkinter` + `ttk` (`clam` theme) | Cross-platform desktop editors, file bars, inline alert banners, and sortable `Treeview` table |
| **Backend / Core** | Pure Python 3.10+ (`converter.py`, `file_ops.py`) | Custom RFC 4180 CSV & RFC 8259 JSON parsers, validators, serializers, and UTF-8 file I/O |
| **CLI** | Python `argparse` (`cli.py`, `main.py`) | Command-line runner supporting file paths and `stdin`/`stdout` |
| **Testing & Tooling** | Python `unittest`, Git | Automated unit, file I/O, CLI round-trip, and GUI smoke tests |

---

## 📸 Demo

![CSV-2-JSON Studio Desktop GUI](docs/screenshots/csv2json-studio-dark.jpg)

Quick example using the built-in sample dataset (`Load Sample` in GUI or `csv2json` in CLI):

**Input CSV**
```csv
id,name,email,role,active,score
101,Alice Johnson,alice@example.com,Engineer,true,98.5
102,"Bob ""Bobby"" Smith",bob@example.com,"Product, Lead",true,91.0
```

**Output JSON**
```json
[
  {
    "id": 101,
    "name": "Alice Johnson",
    "email": "alice@example.com",
    "role": "Engineer",
    "active": true,
    "score": 98.5
  },
  {
    "id": 102,
    "name": "Bob \"Bobby\" Smith",
    "email": "bob@example.com",
    "role": "Product, Lead",
    "active": true,
    "score": 91.0
  }
]
```

---

## 📂 Project Structure

```text
CSV-2-JSON_studio/
├── main.py                  # Unified entry point (launches GUI by default, or CLI with --cli)
├── app.py                   # Tkinter desktop GUI (editors, file bars, table preview, themes)
├── cli.py                   # Command-line interface for csv2json and json2csv workflows
├── converter.py             # Pure-Python CSV/JSON parsers, validators, and serializers
├── file_ops.py              # Safe UTF-8 / UTF-8-BOM local file read/write helpers
├── tests/                   # Automated unittest suite
│   └── test_converter.py    # Unit tests for parsers, validation, file I/O, CLI, and GUI
├── docs/                    # Documentation assets
│   └── screenshots/
│       └── csv2json-studio-dark.jpg  # Desktop GUI screenshot (Dark Mode)
├── .gitignore               # Git ignore rules for macOS and Python cache artifacts
├── LICENSE                  # MIT License
└── README.md                # Project documentation
```

---

## ⚙️ Getting Started

### ✅ Prerequisites

- **Python 3.10 or higher** (uses `X | Y` type union syntax; verified on **Python 3.14.3**)
- **Tkinter** (included with standard macOS/Windows Python installers; on some Linux distros install via `sudo apt install python3-tk`)
- **Git** (to clone the repository)

> **Environment Variables:** None required. CSV-2-JSON Studio runs 100% locally with zero API keys or external configuration.

### 📥 Installation

No virtual environment or `pip install` is required because the project uses only the Python standard library.

```bash
# 1. Clone the repository
git clone https://github.com/pabitralenka07/CSV-2-JSON_studio.git

# 2. Navigate into the project directory
cd CSV-2-JSON_studio

# 3. Verify Python and Tkinter are available
python3 --version
python3 -c "import tkinter; print('Tkinter ready')"
```

### ▶️ Running the Project

#### Desktop GUI Mode

```bash
python3 main.py
```

#### CLI Mode

```bash
# Convert a CSV file to a formatted JSON file
python3 main.py --cli csv2json -i input.csv -o output.json

# Convert a JSON file to CSV (prints to stdout)
python3 main.py --cli json2csv -i input.json
```

---

## 🧪 Testing

The test suite lives in `tests/test_converter.py` and uses Python's built-in `unittest` framework (24 tests covering pure-Python parsing, nested JSON rejection, RFC 4180 quoting, file error handling, CLI round-trips, zero forbidden imports, and GUI smoke checks).

```bash
python3 -m unittest discover -s tests -v
```

---

## 📡 Usage & API Reference

### CLI Options (`python3 main.py --cli ...` or `python3 cli.py ...`)

| Argument / Flag | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `mode` | Yes | — | Conversion direction: `csv2json` or `json2csv` |
| `-i`, `--input` | Yes | — | Input file path, or `-` to read from `stdin` |
| `-o`, `--output` | No | stdout | Output file path (prints to stdout if omitted) |
| `-d`, `--delimiter` | No | `,` | CSV delimiter character (use `\t` for tab) |
| `--indent` | No | `2` | JSON indentation spaces; `0` for minified (`csv2json` only) |
| `--no-infer` | No | `False` | Keep all CSV cells as strings instead of inferring types |

<details>
<summary>💻 More CLI & Python Module Usage Examples</summary>

#### Piping via `stdin` with semicolon delimiter & minified output
```bash
cat data.csv | python3 main.py --cli csv2json -i - -d ';' --indent 0
```

#### Keeping all CSV values as strings
```bash
python3 main.py --cli csv2json -i data.csv -o data.json --no-infer
```

#### Using `converter.py` directly in Python
```python
from converter import csv_to_json, json_to_csv, prettify_json

csv_data = "id,name,active\n101,Alice,true\n102,Bob,false"
json_res = csv_to_json(csv_data, delimiter=",", infer_types=True, indent=2)
print(json_res.text)
print(f"Rows: {json_res.row_count}, Columns: {json_res.column_count}")

csv_res = json_to_csv(json_res.text, delimiter=",")
print(csv_res.text)

minified = prettify_json(json_res.text, indent=None)
```

</details>

<details>
<summary>⌨️ GUI Keyboard Shortcuts & Public Python API Summary</summary>

#### GUI Shortcuts
| Action | macOS | Windows / Linux |
| :--- | :--- | :--- |
| Convert CSV → JSON | `Cmd + Enter` or `Cmd + Shift + J` | `Ctrl + Enter` or `Ctrl + Shift + J` |
| Convert JSON → CSV | `Cmd + Shift + C` | `Ctrl + Shift + C` |
| Clear both editors | `Cmd + K` | `Ctrl + K` |

#### `converter.py` Public Functions
- `csv_to_json(csv_text, *, delimiter=",", infer_types=True, indent=2) -> ConversionResult`
- `json_to_csv(json_text, *, delimiter=",") -> ConversionResult`
- `prettify_json(json_text, indent=2) -> str`
- `parse_csv(text, delimiter=",") -> tuple[list[str], list[list[str]]]`
- `parse_json(text) -> list[dict[str, Any]]`
- `format_csv(headers, rows, delimiter=",") -> str`
- `format_json(rows, indent=2) -> str`

</details>

---

## 🗺️ Roadmap

- [x] Add `LICENSE` file (MIT)
- [ ] Add GitHub Actions CI workflow for automated test runs
- [x] Add live GUI screenshots under `docs/screenshots/`
- [ ] Export parsed table preview directly to `.tsv` or Markdown tables
- [ ] Optional drag-and-drop file loading in the desktop GUI
- [ ] Optional standalone executable packaging (e.g., PyInstaller) for non-Python users

---

## 🤝 Contributing

Contributions, bug reports, and feature ideas are welcome!

1. **Fork** the repository on GitHub.
2. **Create a feature branch**:
   ```bash
   git checkout -b feat/your-feature-name
   ```
3. **Make your changes** and verify all tests pass:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
4. **Commit your changes**:
   ```bash
   git commit -m "Add: brief description of your change"
   ```
5. **Push to your branch** and open a **Pull Request**:
   ```bash
   git push origin feat/your-feature-name
   ```

---

## 📄 License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for details.

---

## 👤 Author & Acknowledgments

- **Author:** Pabitra Lenka — [@pabitralenka07](https://github.com/pabitralenka07)
- **Repository:** [CSV-2-JSON_studio](https://github.com/pabitralenka07/CSV-2-JSON_studio)
