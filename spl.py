import os
import subprocess
import sys
import shutil
from spl_core.lexer import Lexer
from spl_core.parser import Parser
from spl_core.interpreter import Interpreter
from spl_core.errors import SPLError, get_exit_code_info
from spl_core.config import load_config
from spl_core.messages import t

CONFIG = load_config(os.path.dirname(os.path.abspath(__file__)))


def tr(key, **kwargs):
    return t(CONFIG.lang, key, **kwargs)


def resolve_source_path(user_input):
    name = user_input.strip().strip('"').strip("'")
    if not name:
        raise ValueError(tr("empty_name"))
    base_dir = os.path.dirname(os.path.abspath(__file__))
    cwd = os.getcwd()
    def with_ext(p):
        root, ext = os.path.splitext(p)
        return p if ext else p + ".spplc"
    raw = name
    candidates = []
    p = with_ext(raw)
    candidates.append(p)
    if not os.path.isabs(p):
        candidates.append(os.path.join(cwd, p))
        candidates.append(os.path.join(base_dir, p))
        candidates.append(os.path.join(base_dir, "examples", p))
        base_name = with_ext(os.path.basename(raw))
        candidates.append(os.path.join(base_dir, "examples", base_name))
        candidates.append(os.path.join(cwd, "examples", base_name))
    seen = set()
    uniq = []
    for c in candidates:
        norm = os.path.normpath(c)
        key = norm.lower()
        if key not in seen:
            seen.add(key)
            uniq.append(norm)
    for c in uniq:
        if os.path.exists(c):
            return c
    if os.path.isabs(with_ext(raw)):
        return os.path.normpath(with_ext(raw))
    return os.path.normpath(os.path.join(cwd, with_ext(raw)))


def run_file(path, config=None):
    config = config or CONFIG
    with open(path, "r", encoding="utf-8") as f:
        source = f.read()
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    program = parser.parse()
    base_dir = os.path.dirname(os.path.abspath(__file__))
    libs_dir = config.get("libs_dir", "libs")
    if not os.path.isabs(libs_dir):
        libs_dir = os.path.join(base_dir, libs_dir)
    interpreter = Interpreter(libs_dir=libs_dir, loop_limit=config.get_int("loop_limit"))
    return interpreter.run(program)


def _safe_name(path):
    name = os.path.splitext(os.path.basename(path))[0]
    out = []
    for ch in name:
        if ch.isalnum() or ch in ("-", "_"):
            out.append(ch)
        else:
            out.append("_")
    result = "".join(out).strip("_")
    return result or "spl_program"


def _remove_path(path):
    try:
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        elif os.path.exists(path):
            os.remove(path)
    except Exception:
        pass


def _cleanup_build_artifacts(base_dir, build_dir, runner_path):
    for p in [runner_path, build_dir]:
        _remove_path(p)
    try:
        for name in os.listdir(base_dir):
            full = os.path.join(base_dir, name)
            if name.startswith("__spl_build_") and name.endswith(".py"):
                _remove_path(full)
            if name.endswith(".spec"):
                _remove_path(full)
    except Exception:
        pass
    for root, dirs, files in os.walk(base_dir):
        for d in list(dirs):
            if d == "__pycache__":
                _remove_path(os.path.join(root, d))
        dirs[:] = [d for d in dirs if d != "__pycache__"]


def build_exe(source_path, config=None):
    config = config or CONFIG
    lang = config.lang
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_cfg = config.get("exe_output", "dist")
    dist_dir = output_cfg if os.path.isabs(output_cfg) else os.path.join(base_dir, output_cfg)
    build_dir = os.path.join(base_dir, "build")
    os.makedirs(dist_dir, exist_ok=True)
    os.makedirs(build_dir, exist_ok=True)
    with open(source_path, "r", encoding="utf-8") as f:
        source_code = f.read()
    name_cfg = config.get("exe_name", "auto")
    libs_dir = config.get("libs_dir", "libs")
    if not os.path.isabs(libs_dir):
        libs_dir = os.path.join(base_dir, libs_dir)
    program_name = _safe_name(source_path) if name_cfg.lower() == "auto" else _safe_name(name_cfg)
    runner_path = os.path.join(build_dir, f"__spl_build_{program_name}.py")
    lang_repr = repr(lang)
    pause = config.get_bool("exe_pause")
    show_code = config.get_bool("show_exit_code")
    loop_limit = config.get_int("loop_limit")
    runner = "import os\n"
    runner += "import sys\n"
    runner += "from spl_core.lexer import Lexer\n"
    runner += "from spl_core.parser import Parser\n"
    runner += "from spl_core.interpreter import Interpreter\n"
    runner += "from spl_core.errors import SPLError, get_exit_code_info\n"
    runner += "from spl_core.messages import t\n"
    runner += "LANG = " + lang_repr + "\n"
    runner += "EXE_PAUSE = " + repr(pause) + "\n"
    runner += "SHOW_EXIT_CODE = " + repr(show_code) + "\n"
    runner += "LOOP_LIMIT = " + repr(loop_limit) + "\n"
    runner += "SOURCE = " + repr(source_code) + "\n"
    lib_sources = {}
    if os.path.isdir(libs_dir):
        for lib_file in sorted(os.listdir(libs_dir)):
            if lib_file.endswith(".spplib"):
                with open(os.path.join(libs_dir, lib_file), "r", encoding="utf-8") as f:
                    lib_sources[lib_file] = f.read()
    runner += "LIB_SOURCES = " + repr(lib_sources) + "\n"
    runner += "def get_base_dir():\n"
    runner += "    if getattr(sys, 'frozen', False):\n"
    runner += "        return os.path.dirname(sys.executable)\n"
    runner += "    return os.path.dirname(os.path.abspath(__file__))\n"
    runner += "def main():\n"
    runner += "    try:\n"
    runner += "        lexer = Lexer(SOURCE)\n"
    runner += "        tokens = lexer.tokenize()\n"
    runner += "        parser = Parser(tokens)\n"
    runner += "        program = parser.parse()\n"
    runner += "        libs_cfg = " + repr(config.get("libs_dir", "libs")) + "\n"
    runner += "        libs_dir = libs_cfg if os.path.isabs(libs_cfg) else os.path.join(get_base_dir(), libs_cfg)\n"
    runner += "        meipass = getattr(sys, '_MEIPASS', None)\n"
    runner += "        if meipass:\n"
    runner += "            mp = os.path.join(meipass, 'libs')\n"
    runner += "            if os.path.isdir(mp):\n"
    runner += "                libs_dir = mp\n"
    runner += "        if not os.path.isdir(libs_dir):\n"
    runner += "            local_libs = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libs')\n"
    runner += "            if os.path.isdir(local_libs):\n"
    runner += "                libs_dir = local_libs\n"
    runner += "        interpreter = Interpreter(libs_dir=libs_dir, loop_limit=LOOP_LIMIT, lib_sources=LIB_SOURCES)\n"
    runner += "        code = interpreter.run(program)\n"
    runner += "        if code is None:\n"
    runner += "            code = 0\n"
    runner += "        return int(code)\n"
    runner += "    except SPLError as e:\n"
    runner += "        print(e)\n"
    runner += "        return 1\n"
    runner += "    except Exception as e:\n"
    runner += "        print(e)\n"
    runner += "        return 1\n"
    runner += "if __name__ == '__main__':\n"
    runner += "    code = main()\n"
    runner += "    if SHOW_EXIT_CODE:\n"
    runner += "        msg = get_exit_code_info(code, LANG)\n"
    runner += "        print(t(LANG, 'exit_code', code=code, info=msg))\n"
    runner += "    if EXE_PAUSE:\n"
    runner += "        try:\n"
    runner += "            input(t(LANG, 'exe_wait_enter'))\n"
    runner += "        except Exception:\n"
    runner += "            pass\n"
    runner += "    raise SystemExit(code)\n"
    with open(runner_path, "w", encoding="utf-8") as f:
        f.write(runner)
    pyinstaller_cmd = None
    if shutil.which("pyinstaller"):
        pyinstaller_cmd = ["pyinstaller"]
    else:
        pyinstaller_cmd = [sys.executable, "-m", "PyInstaller"]
    cmd = pyinstaller_cmd + [
        "--clean",
        "--name", program_name,
        "--distpath", dist_dir,
        "--workpath", build_dir,
        "--specpath", build_dir,
        "--paths", base_dir,
    ]
    if config.get_bool("exe_onefile"):
        cmd.append("--onefile")
    cmd += [runner_path]
    print(t(lang, "build_creating", name=program_name))
    try:
        proc = subprocess.run(cmd, cwd=base_dir, capture_output=True, text=True)
    except Exception as e:
        print(t(lang, "build_start_failed", msg=e))
        _cleanup_build_artifacts(base_dir, build_dir, runner_path)
        return None
    if proc.returncode != 0:
        print(t(lang, "build_failed"))
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        if out:
            lines = out.splitlines()
            tail = "\n".join(lines[-12:])
            print(t(lang, "build_details"))
            print(tail)
        print(t(lang, "build_pip"))
        _cleanup_build_artifacts(base_dir, build_dir, runner_path)
        return None
    exe_name = program_name + (".exe" if os.name == "nt" else "")
    exe_path = os.path.join(dist_dir, exe_name)
    if os.path.exists(exe_path):
        print(t(lang, "build_created", path=exe_path))
        _cleanup_build_artifacts(base_dir, build_dir, runner_path)
        return exe_path
    print(t(lang, "build_missing", path=exe_path))
    _cleanup_build_artifacts(base_dir, build_dir, runner_path)
    return None


def clear_terminal():
    os.system('cls' if os.name == 'nt' else 'clear')


def wait_enter(message=None):
    message = message or tr("wait_enter")
    try:
        input(message)
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    if CONFIG.get_bool("clear_on_enter"):
        clear_terminal()
    return True


def main():
    print(tr("banner"))
    print(tr("hint"))
    while True:
        try:
            user_input = input(tr("prompt"))
        except (EOFError, KeyboardInterrupt):
            print("\n" + tr("exit"))
            return 0
        cmd = user_input.strip().strip('"').strip("'")
        if cmd.lower() in ("exit", "quit", ":q"):
            print(tr("exit"))
            return 0
        if cmd == "":
            continue
        try:
            path = resolve_source_path(cmd)
        except ValueError as e:
            print(tr("error", msg=e))
            if not wait_enter():
                return 0
            continue
        if not os.path.exists(path):
            print(tr("not_found", path=path))
            print(tr("check_path"))
            if not wait_enter():
                return 0
            continue
        print(tr("file", path=path))
        try:
            if CONFIG.get_bool("build_exe"):
                build_exe(path, CONFIG)
            else:
                print(tr("skip_build"))
            if CONFIG.get_bool("run_program"):
                print(tr("run", path=path))
                code = run_file(path, CONFIG)
                if code is None:
                    code = 0
                if CONFIG.get_bool("show_exit_code"):
                    info = get_exit_code_info(code, CONFIG.lang)
                    print(tr("exit_code", code=code, info=info))
        except SPLError as e:
            print(e)
        except FileNotFoundError as e:
            print(tr("not_found", path=e.filename))
        except Exception as e:
            print(tr("internal", msg=e))
        if not wait_enter():
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
