"""
Evaluation context and engine for pcore.

The Context holds:
- Registered nodes (parsed ASTs)
- Variables (mutable state)
- Registered functions
- A per-evaluation cache for memoized node results

Cache invalidation:
- The cache is cleared at the start of each top-level evaluation.
- Functions that mutate variables (for, sv) must call invalidate_cache()
  to prevent stale results within the same evaluation pass.
"""

from pcore.ast_nodes import (
    Text, NodeRef, VariableRef, FunctionCall, Concat, Expression,
)
from pcore.parser import Parser
from pcore.errors import (
    NodeNotFoundError, VariableNotFoundError,
    FunctionNotFoundError, CircularReferenceError, PcoreError,
)


# Global function registry
FUNCTIONS: dict[str, callable] = {}


def pcore_function(name: str | None = None):
    """
    Decorator to register a function with the pcore engine.

    Usage:
        @pcore_function()          # uses function's __name__
        def my_func(ctx, args): ...

        @pcore_function("alias")   # registers under "alias"
        def my_func(ctx, args): ...
    """
    def decorator(fn):
        fn_name = name or fn.__name__
        FUNCTIONS[fn_name] = fn
        return fn
    return decorator


class Context:
    """
    Holds all state for evaluating a pcore graph.

    Attributes:
        nodes: Mapping of node_id → parsed AST.
        variables: Mutable variable store.
        functions: Mapping of function_name → callable.
    """

    def __init__(self, functions: dict[str, callable] | None = None):
        self.nodes: dict[str, Expression] = {}
        self.variables: dict[str, str] = {}
        self.functions: dict[str, callable] = functions if functions is not None else FUNCTIONS
        self._cache: dict[str, str] = {}
        self._eval_stack: list[str] = []

    def register_node(self, name: str, content: str) -> None:
        """Parse node content and register it under the given name."""
        self.nodes[name] = Parser(content).parse_expression()

    def register_node_ast(self, name: str, ast: Expression) -> None:
        """Register a pre-parsed AST directly."""
        self.nodes[name] = ast

    def invalidate_cache(self) -> None:
        """
        Clear the evaluation cache.
        Must be called by any function that mutates ctx.variables.
        """
        self._cache.clear()

    def get_node_output(self, node_id: str) -> str:
        """
        Top-level entry point: evaluate a node and return its string output.
        Clears the cache first to ensure a fresh evaluation.
        """
        self._cache.clear()
        self._eval_stack.clear()
        return self._eval_node(node_id)

    def _eval_node(self, node_id: str) -> str:
        """Evaluate a single node (with caching and cycle detection)."""
        if node_id in self._cache:
            return self._cache[node_id]

        if node_id not in self.nodes:
            raise NodeNotFoundError(node_id, list(self.nodes.keys()))

        if node_id in self._eval_stack:
            cycle = self._eval_stack[self._eval_stack.index(node_id):] + [node_id]
            raise CircularReferenceError(cycle)

        self._eval_stack.append(node_id)
        try:
            result = self.evaluate(self.nodes[node_id])
            self._cache[node_id] = result
            return result
        finally:
            self._eval_stack.pop()

    def evaluate(self, node: Expression) -> str:
        """
        Recursively evaluate an AST node to a string.
        Uses the internal cache for NodeRef memoization within a pass.
        """
        if isinstance(node, Text):
            return node.value

        if isinstance(node, NodeRef):
            return self._eval_node(node.id)

        if isinstance(node, VariableRef):
            if node.name not in self.variables:
                raise VariableNotFoundError(node.name, list(self.variables.keys()))
            return self.variables[node.name]

        if isinstance(node, FunctionCall):
            if node.name not in self.functions:
                raise FunctionNotFoundError(node.name, list(self.functions.keys()))
            fn = self.functions[node.name]
            return fn(self, node.args)

        if isinstance(node, Concat):
            return "".join(self.evaluate(part) for part in node.parts)

        raise PcoreError(f"Unknown AST node type: {type(node).__name__}")