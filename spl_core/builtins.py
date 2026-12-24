from .errors import SPLTypeError
def _to_string(value):
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)
def builtin_print(*args):
    text = " ".join(_to_string(a) for a in args)
    print(text)
    return None
def builtin_input(prompt=""):
    if not isinstance(prompt, str):
        raise SPLTypeError("input() prompt must be a string")
    return input(prompt)
def make_builtins():
    return {
        "print": builtin_print,
        "input": builtin_input,
    }
