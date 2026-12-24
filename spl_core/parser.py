from typing import List, Optional
from .ast_nodes import (
    Program, AddLib, Block, NumberLiteral, StringLiteral, BoolLiteral, Var,
    UnaryOp, BinaryOp, Assign, FuncCall, Give, ReturnFunc, If, While, ExpressionStatement, Param, FunctionDef
)
from .errors import SPLSyntaxError
from .lexer import Token
class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
    def peek(self, offset=0) -> Token:
        i = self.pos + offset
        if i >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[i]
    def at(self, *types) -> bool:
        return self.peek().type in types
    def advance(self) -> Token:
        tok = self.peek()
        if tok.type != "EOF":
            self.pos += 1
        return tok
    def expect(self, type_, message=None) -> Token:
        tok = self.peek()
        if tok.type != type_:
            msg = message or f"Expected {type_}, got {tok.type}"
            raise SPLSyntaxError(msg, tok.line, tok.column)
        return self.advance()
    def consume_newlines(self):
        while self.at("NEWLINE"):
            self.advance()
    def parse(self) -> Program:
        imports = []
        body = []
        functions = []
        entry_name = None
        self.consume_newlines()
        while not self.at("EOF"):
            if self.at("BANGADD"):
                imports.append(self.parse_add_lib())
                self.consume_newlines()
                continue
            if self.at("FUNCTION"):
                functions.append(self.parse_function())
                self.consume_newlines()
                continue
            if self.at("REGISTRY"):
                if entry_name is not None:
                    tok = self.peek()
                    raise SPLSyntaxError("Only one registry(Main) block is allowed in v0.1", tok.line, tok.column)
                name, block = self.parse_registry()
                entry_name = name
                body.extend(block.statements)
                self.consume_newlines()
                continue
            stmt = self.parse_statement()
            if stmt is not None:
                body.append(stmt)
            self.consume_newlines()
        if entry_name is None:
            entry_name = "Main"
        return Program(line=1, column=1, imports=imports, body=body, functions=functions, entry_name=entry_name)
    def parse_add_lib(self) -> AddLib:
        tok = self.expect("BANGADD")
        self.expect("LPAREN", "Expected '(' after !add")
        self.expect("LIB", "Expected 'Lib' in !add(Lib \"name\")")
        if self.at("COLON"):
            self.advance()
        name_tok = self.expect("STRING", 'Expected library name string, e.g. !add(Lib "iostring")')
        self.expect("RPAREN", "Expected ')' after library name")
        return AddLib(line=tok.line, column=tok.column, name=name_tok.value)
    def parse_registry(self):
        tok = self.expect("REGISTRY")
        self.expect("LPAREN", "Expected '(' after registry")
        name_tok = self.expect("IDENT", "Expected registry name (e.g. Main)")
        self.expect("RPAREN", "Expected ')' after registry name")
        block = self.parse_block_or_inline_block()
        return name_tok.value, block
    def parse_block_or_inline_block(self) -> Block:
        if self.at("NEWLINE"):
            self.consume_newlines()
            if self.at("INDENT"):
                return self.parse_indented_block()
            tok = self.peek()
            return Block(line=tok.line, column=tok.column, statements=[])
        stmt = self.parse_statement()
        tok = self.peek()
        stmts = [stmt] if stmt is not None else []
        return Block(line=tok.line, column=tok.column, statements=stmts)
    def parse_indented_block(self) -> Block:
        indent_tok = self.expect("INDENT")
        statements = []
        self.consume_newlines()
        while not self.at("DEDENT", "EOF"):
            if self.at("END"):
                end_tok = self.advance()
                self.consume_newlines()
                if self.at("DEDENT"):
                    self.advance()
                return Block(line=indent_tok.line, column=indent_tok.column, statements=statements)
            if self.at("NEWLINE"):
                self.advance()
                continue
            stmt = self.parse_statement()
            if stmt is not None:
                statements.append(stmt)
            self.consume_newlines()
        if self.at("DEDENT"):
            self.advance()
        return Block(line=indent_tok.line, column=indent_tok.column, statements=statements)
    def parse_statement(self):
        tok = self.peek()
        if tok.type == "IF":
            return self.parse_if()
        if tok.type == "WHILE":
            return self.parse_while()
        if tok.type == "GIVE":
            return self.parse_give()
        if tok.type == "FUNCTION":
            return self.parse_function()
        if tok.type == "END":
            self.advance()
            return None
        if tok.type == "IDENT" and self.peek(1).type == "OP" and self.peek(1).value == "=":
            return self.parse_assignment()
        expr = self.parse_expression()
        return ExpressionStatement(line=tok.line, column=tok.column, expr=expr)
    def parse_assignment(self) -> Assign:
        name_tok = self.expect("IDENT")
        eq = self.expect("OP")
        if eq.value != "=":
            raise SPLSyntaxError("Expected '=' in assignment", eq.line, eq.column)
        value = self.parse_expression()
        return Assign(line=name_tok.line, column=name_tok.column, name=name_tok.value, value=value)
    def parse_if(self) -> If:
        tok = self.expect("IF")
        condition = self.parse_condition_expr()
        then_block = self.parse_block_or_inline_block()
        else_block = None
        self.consume_newlines()
        if self.at("ELSE"):
            self.advance()
            else_block = self.parse_block_or_inline_block()
        self.consume_newlines()
        if self.at("END"):
            self.advance()
        return If(line=tok.line, column=tok.column, condition=condition, then_block=then_block, else_block=else_block)
    def parse_while(self) -> While:
        tok = self.expect("WHILE")
        condition = self.parse_condition_expr()
        body = self.parse_block_or_inline_block()
        self.consume_newlines()
        if self.at("END"):
            self.advance()
        return While(line=tok.line, column=tok.column, condition=condition, body=body)
    def parse_condition_expr(self):
        if self.at("LPAREN"):
            self.advance()
            expr = self.parse_expression()
            self.expect("RPAREN", "Expected ')' after condition")
            return expr
        return self.parse_expression()
    def parse_give(self):
        tok = self.expect("GIVE")
        if self.at("LPAREN"):
            self.advance()
            if self.at("CODE"):
                self.advance()
                if self.at("COLON"):
                    self.advance()
                code_expr = self.parse_expression()
                self.expect("RPAREN", "Expected ')' after Give(Code: ...)")
                return Give(line=tok.line, column=tok.column, code=code_expr, kind="code")
            if self.at("FUNC"):
                self.advance()
                if self.at("COLON"):
                    self.advance()
                val = None
                if self.at("END"):
                    self.advance()
                    if self.at("RPAREN"):
                        self.advance()
                    return ReturnFunc(line=tok.line, column=tok.column, value=None)
                if not self.at("RPAREN"):
                    val = self.parse_expression()
                self.expect("RPAREN", "Expected ')' after give(Func: ...)")
                if val is None or (isinstance(val, Var) and val.name == "end"):
                    return ReturnFunc(line=tok.line, column=tok.column, value=None)
                return ReturnFunc(line=tok.line, column=tok.column, value=val)
            if self.at("RPAREN"):
                self.advance()
                return Give(line=tok.line, column=tok.column, code=NumberLiteral(tok.line, tok.column, 0), kind="code")
            code_expr = self.parse_expression()
            self.expect("RPAREN", "Expected ')' after Give(...)")
            return Give(line=tok.line, column=tok.column, code=code_expr, kind="code")
        if self.at("CODE"):
            self.advance()
            if self.at("COLON"):
                self.advance()
            code_expr = self.parse_expression()
            return Give(line=tok.line, column=tok.column, code=code_expr, kind="code")
        raise SPLSyntaxError('Expected Give(Code: <value>)', tok.line, tok.column)

    def parse_function(self) -> FunctionDef:
        tok = self.expect("FUNCTION")
        self.expect("LPAREN", "Expected '(' after function")
        params = []
        while not self.at("RPAREN", "EOF"):
            if self.at("NAME"):
                self.advance()
                if self.at("COLON"):
                    self.advance()
                name_tok = self.expect("IDENT", "Expected function name after Name:")
                fname = name_tok.value
            elif self.at("INPUT"):
                self.advance()
                self.expect("TYPE", "Expected 'type' after input")
                if self.at("COLON"):
                    self.advance()
                type_tok = self.expect("TYPE_NAME", "Expected type name (integer/string/bool/any)")
                type_name = type_tok.value
                if self.at("OP") and self.peek().value == "=":
                    self.advance()
                param_tok = self.expect("IDENT", "Expected parameter name after '='")
                params.append(Param(line=param_tok.line, column=param_tok.column, name=param_tok.value, type_name=type_name))
            else:
                t = self.peek()
                raise SPLSyntaxError("Expected 'Name:' or 'input type:' in function header", t.line, t.column)
            if self.at("SEMICOLON"):
                self.advance()
                continue
            break
        self.expect("RPAREN", "Expected ')' after function header")
        body = self.parse_block_or_inline_block()
        self.consume_newlines()
        if self.at("END"):
            self.advance()
        return FunctionDef(line=tok.line, column=tok.column, name=fname if 'fname' in locals() else "", params=params, body=body)
    def parse_expression(self):
        return self.parse_or()
    def parse_or(self):
        node = self.parse_and()
        while self.at("OR"):
            op = self.advance()
            right = self.parse_and()
            node = BinaryOp(line=op.line, column=op.column, op="or", left=node, right=right)
        return node
    def parse_and(self):
        node = self.parse_equality()
        while self.at("AND"):
            op = self.advance()
            right = self.parse_equality()
            node = BinaryOp(line=op.line, column=op.column, op="and", left=node, right=right)
        return node
    def parse_equality(self):
        node = self.parse_comparison()
        while self.at("OP") and self.peek().value in ("==", "!="):
            op = self.advance()
            right = self.parse_comparison()
            node = BinaryOp(line=op.line, column=op.column, op=op.value, left=node, right=right)
        return node
    def parse_comparison(self):
        node = self.parse_term()
        while self.at("OP") and self.peek().value in ("<", ">", "<=", ">="):
            op = self.advance()
            right = self.parse_term()
            node = BinaryOp(line=op.line, column=op.column, op=op.value, left=node, right=right)
        return node
    def parse_term(self):
        node = self.parse_factor()
        while self.at("OP") and self.peek().value in ("+", "-"):
            op = self.advance()
            right = self.parse_factor()
            node = BinaryOp(line=op.line, column=op.column, op=op.value, left=node, right=right)
        return node
    def parse_factor(self):
        node = self.parse_unary()
        while self.at("OP") and self.peek().value in ("*", "/"):
            op = self.advance()
            right = self.parse_unary()
            node = BinaryOp(line=op.line, column=op.column, op=op.value, left=node, right=right)
        return node
    def parse_unary(self):
        if self.at("OP") and self.peek().value == "-":
            op = self.advance()
            return UnaryOp(line=op.line, column=op.column, op="-", operand=self.parse_unary())
        if self.at("NOT"):
            op = self.advance()
            return UnaryOp(line=op.line, column=op.column, op="not", operand=self.parse_unary())
        return self.parse_call()
    def parse_call(self):
        if self.at("FUNC_CALL"):
            return self.parse_func_call()
        node = self.parse_primary()
        if isinstance(node, Var) and self.at("LBRACE", "LPAREN"):
            if self.at("LBRACE"):
                self.advance()
                args, named = self.parse_arguments(closing="RBRACE")
                self.expect("RBRACE", "Expected '}' after function arguments")
            else:
                self.advance()
                args, named = self.parse_arguments(closing="RPAREN")
                self.expect("RPAREN", "Expected ')' after function arguments")
            return FuncCall(line=node.line, column=node.column, name=node.name, args=args, named_args=named)
        return node

    def parse_func_call(self):
        tok = self.expect("FUNC_CALL")
        if self.at("LBRACE"):
            self.advance()
            closing = "RBRACE"
        else:
            self.expect("LPAREN", "Expected '(' after func")
            closing = "RPAREN"
        fname = None
        args = []
        named = {}
        while not self.at(closing, "EOF"):
            if self.at("NAME", "IDENT") and self.peek(1).type == "COLON" and self.peek().value in ("name", "Name"):
                self.advance()
                self.advance()
                fname = self.expect("IDENT", "Expected function name after name:").value
            elif self.at("IDENT") and self.peek(1).type == "COLON" and self.peek().value == "variable":
                self.advance()
                self.advance()
                args.append(self.parse_expression())
            elif self.at("IDENT") and self.peek(1).type == "COLON":
                key = self.advance().value
                self.advance()
                named[key] = self.parse_expression()
            else:
                args.append(self.parse_expression())
            if self.at("SEMICOLON", "COMMA"):
                self.advance()
                continue
            break
        self.expect(closing, "Expected '}' after func arguments" if closing == "RBRACE" else "Expected ')' after func arguments")
        if fname is None:
            raise SPLSyntaxError("Expected 'name: FUNCTIONNAME' in func(...)", tok.line, tok.column)
        return FuncCall(line=tok.line, column=tok.column, name=fname, args=args, named_args=named)

    def parse_arguments(self, closing):
        args = []
        named = {}
        if self.at(closing):
            return args, named
        while True:
            if self.at("CODE") and self.peek(1).type == "COLON":
                key = self.advance().value
                self.advance()
                named[str(key)] = self.parse_expression()
            elif self.at("IDENT") and self.peek(1).type == "OP" and self.peek(1).value == "=":
                key = self.advance().value
                self.advance()
                named[str(key)] = self.parse_expression()
            else:
                args.append(self.parse_expression())
            if self.at("COMMA"):
                self.advance()
                if self.at(closing):
                    break
                continue
            break
        return args, named
    def parse_primary(self):
        tok = self.peek()
        if tok.type == "NUMBER":
            self.advance()
            return NumberLiteral(line=tok.line, column=tok.column, value=tok.value)
        if tok.type == "STRING":
            self.advance()
            return StringLiteral(line=tok.line, column=tok.column, value=tok.value)
        if tok.type == "BOOL":
            self.advance()
            return BoolLiteral(line=tok.line, column=tok.column, value=tok.value)
        if tok.type == "IDENT":
            self.advance()
            return Var(line=tok.line, column=tok.column, name=tok.value)
        if tok.type == "LPAREN":
            self.advance()
            expr = self.parse_expression()
            self.expect("RPAREN", "Expected ')' after expression")
            return expr
        raise SPLSyntaxError(f"Unexpected token in expression: {tok.type}", tok.line, tok.column)
