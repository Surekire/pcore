"""AST node definitions for pcore expressions."""

from dataclasses import dataclass, field
from typing import Union


@dataclass
class Text:
    """Literal text content."""
    value: str


@dataclass
class NodeRef:
    """Reference to another node by id ($id$)."""
    id: str


@dataclass
class VariableRef:
    """Reference to a variable by name (@name)."""
    name: str


@dataclass
class FunctionCall:
    """Function call with arguments. name(args...)"""
    name: str
    args: list = field(default_factory=list)


@dataclass
class Concat:
    """Sequence of parts concatenated together."""
    parts: list = field(default_factory=list)


# Union type for convenience
Expression = Union[Text, NodeRef, VariableRef, FunctionCall, Concat]


def dump(node: Expression, indent: int = 0) -> None:
    """Pretty-print an AST node tree for debugging."""
    pad = "  " * indent
    if isinstance(node, Text):
        print(f"{pad}Text({node.value!r})")
    elif isinstance(node, NodeRef):
        print(f"{pad}NodeRef({node.id!r})")
    elif isinstance(node, VariableRef):
        print(f"{pad}VariableRef({node.name!r})")
    elif isinstance(node, FunctionCall):
        print(f"{pad}FunctionCall({node.name!r}):")
        for i, arg in enumerate(node.args):
            print(f"{pad}  arg[{i}]:")
            dump(arg, indent + 2)
    elif isinstance(node, Concat):
        print(f"{pad}Concat:")
        for part in node.parts:
            dump(part, indent + 1)
    else:
        print(f"{pad}Unknown: {node!r}")