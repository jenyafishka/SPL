from dataclasses import dataclass
from typing import Any, List
from .errors import SPLSyntaxError
KEYWORDS = {
    "registry": "REGISTRY",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "end": "END",
    "and": "AND",
    "or": "OR",
    "not": "NOT",
    "true": "TRUE",
    "false": "FALSE",
    "Lib": "LIB",
    "Code": "CODE",
    "Give": "GIVE",
    "give": "GIVE",
    "function": "FUNCTION",
    "func": "FUNC_CALL",
    "Func": "FUNC",
    "Name": "NAME",
    "input": "INPUT",
    "type": "TYPE",
    "integer": "TYPE_NAME",
    "string": "TYPE_NAME",
    "bool": "TYPE_NAME",
    "any": "TYPE_NAME",
}
@dataclass
class Token:
    type: str
    value: Any
    line: int
    column: int
    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, {self.line}:{self.column})"
class Lexer:
    def __init__(self, source: str):
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
        self.indent_stack = [0]
    def _peek(self, offset=0):
        i = self.pos + offset
        if i >= len(self.source):
            return ""
        return self.source[i]
    def _advance(self, count=1):
        for _ in range(count):
            if self.pos >= len(self.source):
                return ""
            ch = self.source[self.pos]
            self.pos += 1
            if ch == "\n":
                self.line += 1
                self.column = 1
            else:
                self.column += 1
        return self._peek()
    def _add(self, type_, value, line=None, column=None):
        self.tokens.append(Token(type_, value, line or self.line, column or self.column))
    def _read_line_indentation(self):
        count = 0
        i = self.pos
        while i < len(self.source) and self.source[i] in (" ", "\t"):
            if self.source[i] == "\t":
                count += 4
            else:
                count += 1
            i += 1
        rest = self.source[i:] if i < len(self.source) else ""
        is_blank = rest == "" or rest.startswith("\n") or rest.startswith("#")
        return count, is_blank
    def tokenize(self) -> List[Token]:
        at_line_start = True
        while self.pos < len(self.source):
            ch = self._peek()
            if at_line_start:
                count, is_blank = self._read_line_indentation()
                if is_blank:
                    while self._peek() in (" ", "\t"):
                        self._advance()
                    if self._peek() == "#":
                        while self._peek() and self._peek() != "\n":
                            self._advance()
                    if self._peek() == "\n":
                        line, col = self.line, self.column
                        self._advance()
                        self._add("NEWLINE", "\n", line, col)
                        at_line_start = True
                        continue
                    break
                line, col = self.line, self.column
                while self._peek() in (" ", "\t"):
                    self._advance()
                if count > self.indent_stack[-1]:
                    self.indent_stack.append(count)
                    self._add("INDENT", count, line, col)
                else:
                    while count < self.indent_stack[-1]:
                        self.indent_stack.pop()
                        self._add("DEDENT", self.indent_stack[-1], line, col)
                    if count != self.indent_stack[-1]:
                        raise SPLSyntaxError("Inconsistent indentation", line, col)
                at_line_start = False
                continue
            if ch == "\n":
                line, col = self.line, self.column
                self._advance()
                self._add("NEWLINE", "\n", line, col)
                at_line_start = True
                continue
            if ch in (" ", "\t"):
                self._advance()
                continue
            if ch == "#":
                while self._peek() and self._peek() != "\n":
                    self._advance()
                continue
            two = self.source[self.pos:self.pos + 2]
            if two in ("==", "!=", "<=", ">="):
                line, col = self.line, self.column
                self._advance(2)
                self._add("OP", two, line, col)
                continue
            single_map = {
                "(": "LPAREN",
                ")": "RPAREN",
                "{": "LBRACE",
                "}": "RBRACE",
                ",": "COMMA",
                ":": "COLON",
            }
            if ch == ";":
                line, col = self.line, self.column
                self._advance()
                self._add("SEMICOLON", ";", line, col)
                continue
            if ch in single_map:
                line, col = self.line, self.column
                self._advance()
                self._add(single_map[ch], ch, line, col)
                continue
            if ch in ("+", "-", "*", "/", "=", "<", ">"):
                line, col = self.line, self.column
                self._advance()
                self._add("OP", ch, line, col)
                continue
            if ch == "!":
                line, col = self.line, self.column
                if self.source[self.pos:self.pos + 4] == "!add":
                    self._advance(4)
                    self._add("BANGADD", "!add", line, col)
                    continue
                raise SPLSyntaxError("Unknown directive. Expected '!add(... )'", line, col)
            if ch == '"':
                line, col = self.line, self.column
                self._advance()
                chars = []
                while True:
                    c = self._peek()
                    if c == "":
                        raise SPLSyntaxError("Unterminated string literal", line, col)
                    if c == "\n":
                        raise SPLSyntaxError("Unterminated string literal (newline in string)", line, col)
                    if c == '"':
                        self._advance()
                        break
                    if c == "\\":
                        nxt = self._peek(1)
                        escapes = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
                        if nxt in escapes:
                            chars.append(escapes[nxt])
                            self._advance(2)
                            continue
                        if nxt == "":
                            raise SPLSyntaxError("Unterminated string escape", line, col)
                        chars.append(nxt)
                        self._advance(2)
                        continue
                    chars.append(c)
                    self._advance()
                self._add("STRING", "".join(chars), line, col)
                continue
            if ch.isdigit():
                line, col = self.line, self.column
                num = []
                dot_count = 0
                while self._peek().isdigit() or (self._peek() == "." and dot_count == 0):
                    if self._peek() == ".":
                        if not self._peek(1).isdigit():
                            break
                        dot_count += 1
                    num.append(self._peek())
                    self._advance()
                text = "".join(num)
                self._add("NUMBER", float(text) if "." in text else int(text), line, col)
                continue
            if ch.isalpha() or ch == "_":
                line, col = self.line, self.column
                ident = []
                while self._peek().isalnum() or self._peek() == "_":
                    ident.append(self._peek())
                    self._advance()
                name = "".join(ident)
                tok_type = KEYWORDS.get(name, "IDENT")
                if tok_type == "TRUE":
                    self._add("BOOL", True, line, col)
                elif tok_type == "FALSE":
                    self._add("BOOL", False, line, col)
                else:
                    self._add(tok_type, name, line, col)
                continue
            raise SPLSyntaxError(f"Unexpected character: {ch!r}", self.line, self.column)
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self._add("DEDENT", self.indent_stack[-1], self.line, self.column)
        self._add("EOF", None, self.line, self.column)
        return self.tokens
