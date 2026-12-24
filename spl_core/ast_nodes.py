from dataclasses import dataclass, field
from typing import Any, List, Optional
@dataclass
class Node:
    line: int = 1
    column: int = 1
@dataclass
class Program(Node):
    imports: List["AddLib"] = field(default_factory=list)
    body: List[Node] = field(default_factory=list)
    functions: List["FunctionDef"] = field(default_factory=list)
    entry_name: Optional[str] = None
@dataclass
class AddLib(Node):
    name: str = ""
@dataclass
class Block(Node):
    statements: List[Node] = field(default_factory=list)
@dataclass
class NumberLiteral(Node):
    value: Any = 0
@dataclass
class StringLiteral(Node):
    value: str = ""
@dataclass
class BoolLiteral(Node):
    value: bool = False
@dataclass
class Var(Node):
    name: str = ""
@dataclass
class UnaryOp(Node):
    op: str = ""
    operand: Optional[Node] = None
@dataclass
class BinaryOp(Node):
    op: str = ""
    left: Optional[Node] = None
    right: Optional[Node] = None
@dataclass
class Assign(Node):
    name: str = ""
    value: Optional[Node] = None
@dataclass
class FuncCall(Node):
    name: str = ""
    args: List[Node] = field(default_factory=list)
    named_args: dict = field(default_factory=dict)
@dataclass
class Give(Node):
    code: Optional[Node] = None
    kind: str = "code"
@dataclass
class ReturnFunc(Node):
    value: Optional[Node] = None
@dataclass
class If(Node):
    condition: Optional[Node] = None
    then_block: Optional[Block] = None
    else_block: Optional[Block] = None
@dataclass
class While(Node):
    condition: Optional[Node] = None
    body: Optional[Block] = None
@dataclass
class ExpressionStatement(Node):
    expr: Optional[Node] = None
@dataclass
class Param(Node):
    name: str = ""
    type_name: str = "any"
@dataclass
class FunctionDef(Node):
    name: str = ""
    params: List[Param] = field(default_factory=list)
    body: Optional[Block] = None
