# SPL (Simple Programming Language)

A simple educational programming language with easy syntax, compiled to standalone `.exe` files. Code reads almost like plain instructions.

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Installation](#installation)
- [Writing SPL Code](#writing-spl-code)
- [Libraries](#libraries)
- [Configuration (`spl.config`)](#configuration-splconfig)
- [Building `.exe`](#building-exe)
- [Language Support](#language-support)
- [Examples](#examples)
- [Project Structure](#project-structure)

## 🚀 Quick Start

```bash
# 1. Install Python
python --version  # Should be Python 3.8+

# 2. Run SPL
python spl.py

# 3. Enter file name when prompted
hello

# 4. Or write a file first
# !add(Lib "iostring")
# registry(Main)
#   print{"Hello World!"}
#   Give(Code: 0)

# 5. Build .exe (automatic on run if build_exe=true)
```

## 📦 Installation

1. Clone or download this repository
2. Ensure Python 3.8+ is installed
3. No external dependencies needed - everything is self-contained

**Directory structure:**
```
SPL/
├── spl.py              # Main CLI / compiler
├── spl.config          # Configuration file
├── dist/               # Output folder for .exe files
├── build/              # Temporary build artifacts (cleaned after)
├── libs/               # Library files (.spplib)
├── docs/               # Documentation (index.html in 6 languages)
├── premier.html        # Interactive 5-slide presentation
├── premere.html        # Legacy premiere page
└── examples/           # Example .spplc programs
```

## 📝 Writing SPL Code

SPL files use the `.spplc` extension. Minimum program structure:

```spl
!add(Lib "iostring")   # Import I/O library
registry(Main)         # Entry point

  print{"Hello World!"}  # Output text
  Give(Code: 0)          # Exit with code 0
```

### Syntax Overview

| Construct | Syntax | Description |
|-----------|--------|-------------|
| **Library import** | `!add(Lib "name")` | Include a library from `libs/` |
| **Entry point** | `registry(Main)` | Marks program start |
| **Print** | `print{value}` | Output to console |
| **Input** | `input{"prompt"}` | Read string from console |
| **Exit** | `Give(Code: N)` | Exit with code N (0=success) |
| **Comments** | `# text` | Single-line comments |
| **If/Else** | `if (cond) ... else ... end` | Conditional block |
| **While** | `while (cond) ... end` | Loop block |
| **Functions** | `function(Name: fname; input type: type = variable) ... give(Func: end)` | Define function |
| **Call function** | `func(name: fname; variable: value)` | Call a defined function |

### Types

- `integer` - Whole numbers: `0`, `42`, `-7`
- `string` - Double-quoted: `"Hello"`
- `bool` - `true`, `false`

### Operators

- Arithmetic: `+`, `-`, `*`, `/` (normal division)
- Comparison: `==`, `!=`, `<`, `>`, `<=`, `>=`
- Logic: `and`, `or`, `not`
- Assignment: `=`

### Example: Full Program

```spl
!add(Lib "iostring")
!add(Lib "math")
!add(Lib "time")

registry(Main)
  x = 7
  is_big = x > 5
  
  if (is_big)
    print{"x is big"}
  else
    print{"x is small"}
  end
  
  print{"7 doubled = "}
  print{pow(2, 3)}
  
  print{"Current time: "}
  print{now_time()}
  
  Give(Code: 0)
```

## 📚 Libraries

SPL libraries have `.spplib` extension and live in `libs/`. Each library contains:

- **`@lib name="..."`** - Metadata
- **`[exports]`** - Function mappings to Python
- **`[python]`** - Python implementation (optional, some use builtins)

### Built-in Libraries (21 total)

| Library | Purpose | Key Functions |
|---------|---------|--------------|
| `iostring` | Input/output | `print`, `input` |
| `math` | Mathematics | `abs`, `pow`, `max`, `min` |
| `time` | Time/date queries | `now_time`, `now_date`, `format_now`, `sleep` |
| `random` | Random values | `random_int`, `random_float`, `random_bool` |
| `string` | String operations | `upper`, `lower`, `strip`, `replace`, `reverse` |
| `list` | List operations | `make_list`, `size`, `first`, `last`, `push`, `pop` |
| `convert` | Type conversion | `to_int`, `to_float`, `to_str`, `to_bool` |
| `file` | File I/O | `read_file`, `write_file`, `file_exists` |
| `system` | System info | `os_name`, `cwd`, `list_dir` |
| `json` | JSON tools | `to_json`, `parse_json`, `json_pretty` |
| `geometry` | Geometry | `circle_area`, `circle_perimeter`, `is_prime` |
| `stats` | Statistics | `mean`, `median`, `mode`, `sum_val` |
| `crypto` | Hashing/encoding | `md5`, `sha256`, `base64_encode`, `rot13` |
| `text_art` | Console styling | `color`, `bold`, `banner`, `rainbow` |
| `csv` | CSV tables | `csv_parse`, `csv_format`, `csv_column` |
| `log` | Timestamped logging | `log_info`, `log_warn`, `log_error` |
| `cli` | Console UI | `cli_menu`, `cli_progress`, `cli_confirm` |
| `units` | Unit conversion | `km_to_mi`, `c_to_f`, `sec_to_hms` |
| `regex` | Pattern matching | `re_match`, `is_email`, `is_digits` |
| `timer` | Stopwatch | `timer_start`, `timer_elapsed`, `timer_stop`, `timer_format` |
| `gui` | graphic interface | `button_create, input_field, show_message, get_input, clear_screen, draw_label, set_window_title, window_loop` |

### Creating Your Own Library

Create a `.spplib` file in `libs/` with this structure:

```spl
@lib name="mylib"
@lib version="1.0"
@lib description="My custom library"

[exports]
my_func = python.my_func
another_func = python.another_func

[python]
def my_func(x):
    return f"Hello, {x}!"

def another_func():
    return 42
```

After creating, use in your program:

```spl
!add(Lib "mylib")
registry(Main)
  print{my_func("World")}
  Give(Code: 0)
```

## ⚙️ Configuration (`spl.config`)

Create `spl.config` in the project root. Format: `key=value // comment` or `# comment`

### Configuration Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `lang` | `en` | Language: `en` or `ru`. Affects compiler and `.exe` messages |
| `build_exe` | `true` | Build `.exe` before running |
| `run_program` | `true` | Run program after building |
| `clear_on_enter` | `true` | Clear terminal on Enter press |
| `show_exit_code` | `true` | Show Give(Code: N) description |
| `exe_pause` | `true` | Wait for Enter before `.exe` closes |
| `exe_name` | `auto` | Output `.exe` name |
| `exe_output` | `dist` | Output folder for `.exe` |
| `exe_onefile` | `true` | Single-file `.exe` (embeds all sources/libs) |
| `libs_dir` | `libs` | Folder with `.spplib` libraries |
| `loop_limit` | `1000000` | Maximum while loop iterations |

**Example `spl.config`:**
```ini
# SPL Configuration
lang=en // your language en или ru
build_exe=true
run_program=true
clear_on_enter=true
show_exit_code=true
exe_pause=true
exe_name=auto
exe_output=dist
exe_onefile=true
libs_dir=libs
loop_limit=1000000
```

### Language Switching

Change `lang=en` or `lang=ru` in `spl.config`. All messages (compiler output, error codes, `.exe` prompts) will switch languages. Also supported directly in the interactive `premer.html`.

## 🔨 Building `.exe`

The `.exe` is **fully standalone** - it embeds the program source, all library texts, and `spl.config` settings inside itself. No external `libs/` folder or `spl.py` is needed after building.

**How it works:**
1. When `build_exe=true` (default), `spl.py` automatically builds a `.exe`
2. The `.exe` contains everything needed to run
3. Copy it to a flash drive or another computer - it works alone

**Example:** After running `python spl.py` with `hello.spplc`:
```
[SPL] Создание .exe: hello.exe
[SPL] EXE создан: dist\hello.exe
```

The resulting `dist/hello.exe` can be run independently.

## 🌐 Language Support

SPL supports 6 languages for documentation and messages:

| Language Code | Description |
|--------------|-------------|
| `ru` | Russian |
| `en` | English |
| `zh` | Chinese (简体) |
| `id` | Indonesian |
| `ko` | Korean |
| `mu` | Murinsky (special style) |

**Switching languages:**
- Edit `spl.config`: `lang=ru`
- Or use the language switcher in `premer.html`
- Documentation in `docs/index.html` has 6 language tabs

## 📂 Example Programs

### Hello World
```spl
!add(Lib "iostring")
registry(Main)
  print{"Hello World!"}
  Give(Code: 0)
```

### Conditions & Bool
```spl
!add(Lib "iostring")
registry(Main)
  x = 7
  is_big = x > 5
  if (is_big)
    print{"x is big"}
  else
    print{"x is small"}
  end
  Give(Code: 0)
```

### Loop & Arithmetic
```spl
!add(Lib "iostring")
registry(Main)
  i = 1
  sum = 0
  while (i <= 5)
    sum = sum + i
    i = i + 1
  end
  print{"Sum 1..5 = "}
  print{sum}
  Give(Code: 0)
```

### Custom Function
```spl
!add(Lib "iostring")
registry(Main)
  func(name: say; variable: "Hello from function!")
  Give(Code: 0)

function(Name: say; input type: string = variable)
  print{variable}
  give(Func: end)
```

### Using Multiple Libraries
```spl
!add(Lib "iostring")
!add(Lib "math")
!add(Lib "time")
!add(Lib "random")

registry(Main)
  print{"PI: "}
  print{pow(22, 7)}  # or use math functions
  print{"Random: "}
  print{random_int(1, 100)}
  print{"Time: "}
  print{now_time()}
  Give(Code: 0)
```

## 🛠 Project Structure

```
SPL/
├── spl.py              # Main interpreter & compiler
├── spl.config          # User configuration
├── spl_core/           # Core Python module
│   ├── __init__.py
│   ├── lexer.py        # Tokenizer
│   ├── parser.py       # Parser
│   ├── interpreter.py# Interpreter
│   ├── loader.py       # Library loader
│   ├── errors.py       # Exit codes & messages
│   ├── messages.py     # Localized strings (ru/en)
│   └── config.py       # Config parsing
├── libs/               # 21 .spplib libraries
│   ├── iostring.spplib
│   ├── time.spplib
│   ├── math.spplib
│   ├── ... (18 more)
│   ├── geometry.spplib   # New
│   ├── stats.spplib      # New
│   ├── crypto.spplib     # New
│   ├── text_art.spplib   # New
│   ├── csv.spplib        # New
│   ├── log.spplib        # New
│   ├── cli.spplib        # New
│   ├── units.spplib      # New
│   ├── regex.spplib      # New
│   ├── timer.spplib      # New
│   └── gui.spplib        # New
├── dist/               # Built .exe files
├── build/              # Temporary build folder (cleaned after)
├── docs/               # Multi-language documentation
│   └── index.html      # 6 languages, 12 sections
├── premier.html        # Interactive presentation (5 slides)
├── premere.html        # Legacy page
└── examples/           # Example .spplc programs
    ├── hello.spplc
    ├── function.spplc
    ├── error_code.spplc
    ├── time_example.spplc
    ├── more_libs.spplc
    ├── gui_demo.spplc
    └── gui_basic.spplc
```

## 📄 GitHub Metadata

This project is ready for GitHub. Recommended `gitignore`:
```
# Python
__pycache__/
*.pyc
*.pyo
*.pyd
.Python

# Build artifacts
build/
*.exe

# User settings
spl.config

# Temp files
*.tmp
```

## 🆘 Troubleshooting

| Issue | Solution |
|-------|----------|
| `.exe` flashes and closes | Set `exe_pause=true` in `spl.config` |
| "Library not found" | Ensure `libs/` folder exists and `!add(Lib "name")` is correct |
| Messages in wrong language | Check `lang=` in `spl.config` |
| Build fails | Check `loop_limit` is reasonable (default 1000000) |
| `spl.py` not found | Use `py spl.py` or add to PATH |

## 📞 Need Help?

- Check `docs/index.html` for comprehensive documentation in 6 languages
- Run `python spl.py` and follow the prompts
- Review `examples/` for working programs
- Use `premer.html` for an interactive tour

---

**SPL v0.1** - Simple Programming Language  
Built with Python, standalone `.exe` generation, multilingual support.