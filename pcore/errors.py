"""Exception hierarchy for pcore errors."""


class PcoreError(Exception):
    """Base exception for all pcore errors."""
    pass


class ParseError(PcoreError):
    """Raised when the parser encounters invalid syntax."""

    def __init__(self, message: str, position: int | None = None):
        if position is not None:
            message = f"Position {position}: {message}"
        super().__init__(message)
        self.position = position


class NodeNotFoundError(PcoreError):
    """Raised when a referenced node does not exist."""

    def __init__(self, node_id: str, available: list[str]):
        super().__init__(
            f"Node '{node_id}' not found. Available nodes: {', '.join(available) or '(none)'}"
        )
        self.node_id = node_id


class VariableNotFoundError(PcoreError):
    """Raised when a referenced variable has not been set."""

    def __init__(self, name: str, available: list[str]):
        super().__init__(
            f"Variable '@{name}' not set. Set variables: {', '.join(available) or '(none)'}"
        )
        self.name = name


class FunctionNotFoundError(PcoreError):
    """Raised when a called function is not registered."""

    def __init__(self, name: str, available: list[str]):
        super().__init__(
            f"Function '{name}' not registered. Available functions: {', '.join(sorted(available))}"
        )
        self.name = name


class CircularReferenceError(PcoreError):
    """Raised when a circular node dependency is detected."""

    def __init__(self, cycle: list[str]):
        super().__init__(f"Circular reference detected: {' -> '.join(cycle)}")
        self.cycle = cycle