from typing import Any, Dict, List
from .ast_nodes import (
    Program, Block, NumberLiteral, StringLiteral, BoolLiteral, Var,
    UnaryOp, BinaryOp, Assign, FuncCall, Give, ReturnFunc, If, While, ExpressionStatement, FunctionDef
)
from .context import Environment
from .errors import SPLRuntimeError, SPLTypeError, SPLNameError, SPLExit
from .builtins import make_builtins
from .loader import load_spllib
def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)
def _truthy(value: Any) -> bool:
    return bool(value)
class SPLFuncReturn(Exception):
    def __init__(self, value=None):
        self.value = value
        super().__init__('function return')

class Interpreter:
    def __init__(self, libs_dir: str, loop_limit: int = 1_000_000, lib_sources: Dict[str, str] = None):
        self.libs_dir = libs_dir
        self.loop_limit = int(loop_limit)
        self.lib_sources = lib_sources or {}
        self.globals = Environment()
        self.builtins = make_builtins()
        self.loaded_libs = set()
        self.functions = {}
        for name, fn in self.builtins.items():
            self.globals.define(name, fn)
    def run(self, program: Program) -> int:
        for imp in program.imports:
            self.load_library(imp.name, line=imp.line, column=imp.column)
        for fn in program.functions:
            self.functions[fn.name] = fn
            self.globals.define(fn.name, self._make_callable(fn))
        try:
            self.execute_block(program.body, self.globals)
        except SPLExit as e:
            return int(e.code)
        return 0
    def load_library(self, name: str, line=None, column=None):
        if name in self.loaded_libs:
            return
        try:
            exported = load_spllib(name, self.libs_dir, self.builtins, interpreter_globals=self.globals.values, lib_sources=self.lib_sources)
        except SPLRuntimeError as e:
            if e.line is None:
                e.line = line
                e.column = column
            raise
        meta = exported.pop("__lib_meta__", None)
        for symbol_name, value in exported.items():
            self.globals.define(symbol_name, value)
        self.loaded_libs.add(name)
        if meta:
            libs_meta = self.globals.values.get("__libs_meta__")
            if not isinstance(libs_meta, dict):
                libs_meta = {}
                self.globals.define("__libs_meta__", libs_meta)
            libs_meta[name] = meta
    def execute_block(self, statements: List[Any], env: Environment):
        for stmt in statements:
            self.execute(stmt, env)
    def execute(self, node: Any, env: Environment):
        if node is None:
            return None
        if isinstance(node, Block):
            self.execute_block(node.statements, env)
            return None
        if isinstance(node, Assign):
            value = self.evaluate(node.value, env)
            env.set(node.name, value, line=node.line, column=node.column)
            return None
        if isinstance(node, ExpressionStatement):
            self.evaluate(node.expr, env)
            return None
        if isinstance(node, FuncCall):
            self.evaluate(node, env)
            return None
        if isinstance(node, ReturnFunc):
            val = self.evaluate(node.value, env) if node.value is not None else None
            raise SPLFuncReturn(val)
        if isinstance(node, Give):
            code_val = self.evaluate(node.code, env) if node.code is not None else 0
            if not isinstance(code_val, int) or isinstance(code_val, bool):
                raise SPLTypeError("Give(Code: ...) expects an integer code", node.line, node.column)
            raise SPLExit(code_val)
        if isinstance(node, If):
            cond = self.evaluate(node.condition, env)
            if _truthy(cond):
                self.execute(node.then_block, env)
            elif node.else_block is not None:
                self.execute(node.else_block, env)
            return None
        if isinstance(node, While):
            iterations = 0
            max_iterations = self.loop_limit
            while _truthy(self.evaluate(node.condition, env)):
                self.execute(node.body, env)
                iterations += 1
                if iterations > max_iterations:
                    raise SPLRuntimeError(f"While loop exceeded iteration limit ({max_iterations})", node.line, node.column)
            return None
        self.evaluate(node, env)
        return None
    def evaluate(self, node: Any, env: Environment):
        if isinstance(node, NumberLiteral):
            return node.value
        if isinstance(node, StringLiteral):
            return node.value
        if isinstance(node, BoolLiteral):
            return node.value
        if isinstance(node, Var):
            return env.get(node.name, line=node.line, column=node.column)
        if isinstance(node, UnaryOp):
            return self.eval_unary(node, env)
        if isinstance(node, BinaryOp):
            return self.eval_binary(node, env)
        if isinstance(node, FuncCall):
            return self.eval_call(node, env)
        if isinstance(node, ExpressionStatement):
            return self.evaluate(node.expr, env)
        raise SPLRuntimeError(f"Unsupported expression/node: {type(node).__name__}", getattr(node, 'line', None), getattr(node, 'column', None))
    def eval_unary(self, node: UnaryOp, env: Environment):
        value = self.evaluate(node.operand, env)
        if node.op == "-":
            if not _is_number(value):
                raise SPLTypeError("Unary '-' expects a number", node.line, node.column)
            return -value
        if node.op == "not":
            return not _truthy(value)
        raise SPLRuntimeError(f"Unknown unary operator '{node.op}'", node.line, node.column)
    def eval_binary(self, node: BinaryOp, env: Environment):
        op = node.op
        if op == "and":
            left = self.evaluate(node.left, env)
            return self.evaluate(node.right, env) if _truthy(left) else left
        if op == "or":
            left = self.evaluate(node.left, env)
            return left if _truthy(left) else self.evaluate(node.right, env)
        left = self.evaluate(node.left, env)
        right = self.evaluate(node.right, env)
        if op == "+":
            if _is_number(left) and _is_number(right):
                return left + right
            if isinstance(left, str) and isinstance(right, str):
                return left + right
            if isinstance(left, str) and _is_number(right):
                return left + str(right)
            if _is_number(left) and isinstance(right, str):
                return str(left) + right
            raise SPLTypeError("Operator '+' supports numbers or strings", node.line, node.column)
        if op == "-":
            self._ensure_numbers(op, left, right, node)
            return left - right
        if op == "*":
            self._ensure_numbers(op, left, right, node)
            return left * right
        if op == "/":
            self._ensure_numbers(op, left, right, node)
            if right == 0:
                raise SPLRuntimeError("Division by zero", node.line, node.column)
            return left / right
        if op in ("==", "!=", "<", ">", "<=", ">="):
            return self._compare(op, left, right, node)
        raise SPLRuntimeError(f"Unknown operator '{op}'", node.line, node.column)
    def _ensure_numbers(self, op, left, right, node):
        if not (_is_number(left) and _is_number(right)):
            raise SPLTypeError(f"Operator '{op}' expects numbers", node.line, node.column)
    def _compare(self, op, left, right, node):
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if _is_number(left) and _is_number(right):
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
        if isinstance(left, str) and isinstance(right, str):
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
        raise SPLTypeError(f"Operator '{op}' cannot compare {type(left).__name__} and {type(right).__name__}", node.line, node.column)
    def eval_call(self, node: FuncCall, env: Environment):
        try:
            func = env.get(node.name, line=node.line, column=node.column)
        except SPLNameError as e:
            raise SPLNameError(f"Unknown function '{node.name}'", node.line, node.column) from None
        if not callable(func):
            raise SPLTypeError(f"'{node.name}' is not a function", node.line, node.column)
        args = [self.evaluate(a, env) for a in node.args]
        kwargs = {k: self.evaluate(v, env) for k, v in node.named_args.items()}
        if node.name in self.functions:
            fn = self.functions[node.name]
            if len(args) + len(kwargs) != len(fn.params):
                raise SPLRuntimeError(f"Function '{node.name}' expects {len(fn.params)} argument(s)", node.line, node.column)
            call_env = Environment(self.globals)
            arg_values = []
            for a in args:
                arg_values.append(a)
            for i, param in enumerate(fn.params):
                if param.name in kwargs:
                    value = kwargs[param.name]
                elif i < len(arg_values):
                    value = arg_values[i]
                else:
                    raise SPLRuntimeError(f"Missing argument '{param.name}' for function '{node.name}'", node.line, node.column)
                self._check_type(value, param.type_name, node)
                call_env.define(param.name, value)
            try:
                self.execute_block(fn.body.statements, call_env)
            except SPLFuncReturn as r:
                return r.value
            return None
        if node.name == "Give":
            code = kwargs.get("Code", args[0] if args else 0)
            if not isinstance(code, int) or isinstance(code, bool):
                raise SPLTypeError("Give(Code: ...) expects an integer code", node.line, node.column)
            raise SPLExit(code)
        try:
            return func(*args, **kwargs)
        except TypeError as e:
            raise SPLRuntimeError(f"Error calling '{node.name}': {e}", node.line, node.column) from None
    def _make_callable(self, fn):
        def _call(*args, **kwargs):
            if len(args) + len(kwargs) != len(fn.params):
                raise SPLRuntimeError(f"Function '{fn.name}' expects {len(fn.params)} argument(s)")
            call_env = Environment(self.globals)
            arg_values = list(args)
            for i, param in enumerate(fn.params):
                if param.name in kwargs:
                    value = kwargs[param.name]
                elif i < len(arg_values):
                    value = arg_values[i]
                else:
                    raise SPLRuntimeError(f"Missing argument '{param.name}' for function '{fn.name}'")
                self._check_type(value, param.type_name)
                call_env.define(param.name, value)
            try:
                self.execute_block(fn.body.statements, call_env)
            except SPLFuncReturn as r:
                return r.value
            return None
        return _call
    def _check_type(self, value, type_name, node=None):
        line = getattr(node, 'line', None)
        column = getattr(node, 'column', None)
        if type_name == 'integer':
            if not isinstance(value, int) or isinstance(value, bool):
                raise SPLTypeError(f"Expected integer for parameter, got {type(value).__name__}", line, column)
        elif type_name == 'string':
            if not isinstance(value, str):
                raise SPLTypeError(f"Expected string for parameter, got {type(value).__name__}", line, column)
        elif type_name == 'bool':
            if not isinstance(value, bool):
                raise SPLTypeError(f"Expected bool for parameter, got {type(value).__name__}", line, column)
