import os
import re
from typing import Dict, Any
from .errors import SPLRuntimeError
def _parse_metadata(text: str) -> Dict[str, str]:
    meta = {}
    for key in ("name", "version", "description"):
        m = re.search(rf'^@lib\s+{key}\s*=\s*"([^"]*)"\s*$', text, re.MULTILINE)
        if m:
            meta[key] = m.group(1)
    return meta
def _extract_section(text: str, section_name: str) -> str:
    pattern = re.compile(rf"^\[{re.escape(section_name)}\]\s*$", re.MULTILINE)
    m = pattern.search(text)
    if not m:
        return ""
    start = m.end()
    next_m = re.search(r"^\[[A-Za-z_][A-Za-z0-9_\-]*\]\s*$", text[start:], re.MULTILINE)
    end = start + next_m.start() if next_m else len(text)
    return text[start:end].strip("\n")
def _parse_exports(exports_text: str) -> Dict[str, str]:
    exports = {}
    for raw in exports_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise SPLRuntimeError(f"Invalid export line in library: {raw!r}")
        left, right = line.split("=", 1)
        exports[left.strip()] = right.strip()
    return exports
def load_spllib(lib_name: str, libs_dir: str, builtins: Dict[str, Any], interpreter_globals: Dict[str, Any] = None, lib_sources: Dict[str, str] = None) -> Dict[str, Any]:
    filename = lib_name if lib_name.endswith(".spplib") else f"{lib_name}.spplib"
    embedded = lib_sources or {}
    if filename in embedded:
        text = embedded[filename]
        path = "<embedded>"
    else:
        path = os.path.join(libs_dir, filename)
        if not os.path.exists(path):
            raise SPLRuntimeError(f"Library '{lib_name}' not found. Expected file: {path}")
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    meta = _parse_metadata(text)
    exports_text = _extract_section(text, "exports")
    python_text = _extract_section(text, "python")
    export_map = _parse_exports(exports_text)
    python_env: Dict[str, Any] = {}
    if python_text:
        safe_globals = {
            "__builtins__": {
                "__import__": __import__,
                "len": len,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "list": list,
                "dict": dict,
                "tuple": tuple,
                "set": set,
                "range": range,
                "min": min,
                "max": max,
                "abs": abs,
                "sum": sum,
                "sorted": sorted,
                "round": round,
                "any": any,
                "all": all,
                "enumerate": enumerate,
                "zip": zip,
                "isinstance": isinstance,
                "Exception": Exception,
                "ValueError": ValueError,
                "TypeError": TypeError,
                "print": print,
                "input": input,
            }
        }
        exec(python_text, safe_globals)
        python_env.update(safe_globals)
    exported: Dict[str, Any] = {}
    for public_name, target in export_map.items():
        if target.startswith("builtin."):
            key = target[len("builtin."):]
            if key not in builtins:
                raise SPLRuntimeError(f"Library '{lib_name}' exports unknown builtin '{key}'")
            exported[public_name] = builtins[key]
        elif target.startswith("python."):
            key = target[len("python."):]
            if key not in python_env:
                raise SPLRuntimeError(f"Library '{lib_name}' exports unknown python symbol '{key}'")
            exported[public_name] = python_env[key]
        else:
            raise SPLRuntimeError(
                f"Unsupported export target '{target}' in library '{lib_name}'. Use 'builtin.*' or 'python.*'"
            )
    exported["__lib_meta__"] = {
        "name": meta.get("name", lib_name),
        "version": meta.get("version", "0.0"),
        "description": meta.get("description", ""),
        "path": path,
    }
    return exported
