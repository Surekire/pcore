"""
Built-in pcore functions.

Each function takes (ctx: Context, args: list[Expression]) and returns a string.
Args are AST nodes that must be evaluated via ctx.evaluate().

IMPORTANT: If a function mutates ctx.variables, it MUST call
ctx.invalidate_cache() to prevent stale cached results.
"""

import itertools

from pcore.context import Context, pcore_function
from pcore.errors import PcoreError


def read_str_list(s: str) -> list[str]:
    """
    Parse a string of the form '[a, b, c]' into a Python list.

    Handles:
    - Whitespace around items
    - Empty list: '[]' → []
    - Single item: '[a]' → ['a']
    - No brackets: 'a, b' → ['a', 'b']
    """
    s = s.strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    s = s.strip()
    if not s:
        return []
    return [item.strip() for item in s.split(",")]


@pcore_function("l")
def to_list(ctx: Context, args: list) -> str:
    """
    Create a list string from arguments.
    Usage: l(item1, item2, item3) → "[item1,item2,item3]"
    """
    evaluated = [ctx.evaluate(a) for a in args]
    return "[" + ",".join(evaluated) + "]"


@pcore_function("r")
def repeat(ctx: Context, args: list) -> str:
    """
    Repeat a string N times.
    Usage: r($text$, 5) → texttexttexttext text
    """
    if len(args) < 2:
        raise PcoreError("r() requires 2 arguments: r(text, count)")
    text = ctx.evaluate(args[0])
    try:
        count = int(ctx.evaluate(args[1]))
    except ValueError as e:
        raise PcoreError(f"r(): count must be an integer, got: {ctx.evaluate(args[1])!r}") from e
    return text * count


@pcore_function("for")
def for_loop(ctx: Context, args: list) -> str:
    """
    Iterate over the cartesian product of multiple lists.

    Usage:
        for(template, var_names, list1, list2, ...)
        for(template, var_names, list1, list2, ..., sep)

    If the last argument evaluates to a string that is NOT a list
    (i.e. does not start with '['), it is treated as the join separator.

    Args:
        args[0]: Template (AST, evaluated per iteration)
        args[1]: "[name1, name2, ...]" variable names
        args[2:]: "[item1, item2, ...]" value lists
        args[-1] (optional): separator string between iterations

    Returns:
        All template evaluations joined by the separator (default: "").
    """
    if len(args) < 3:
        raise PcoreError(
            "for() requires at least 3 arguments: for(template, var_names, list1, ...)"
        )

    template = args[0]
    var_names = read_str_list(ctx.evaluate(args[1]))
    list_args = args[2:]

    # Detect optional separator: last arg is a plain string (not a list)
    sep = ""
    last_evaluated = ctx.evaluate(list_args[-1])
    if not last_evaluated.startswith("["):
        sep = last_evaluated
        list_args = list_args[:-1]

    lists = [read_str_list(ctx.evaluate(a)) for a in list_args]

    if len(var_names) < len(lists):
        raise PcoreError(
            f"for(): not enough variable names. "
            f"Got {len(var_names)} names {var_names}, need {len(lists)} for {len(lists)} lists."
        )

    result_parts: list[str] = []

    for combo in itertools.product(*lists):
        ctx.invalidate_cache()

        saved: dict[str, str | None] = {}
        try:
            for var_name, value in zip(var_names, combo):
                saved[var_name] = ctx.variables.get(var_name)
                ctx.variables[var_name] = value
            result_parts.append(ctx.evaluate(template))
        finally:
            for var_name, old_val in saved.items():
                if old_val is None:
                    ctx.variables.pop(var_name, None)
                else:
                    ctx.variables[var_name] = old_val

    return sep.join(result_parts)


@pcore_function("zip")
def zip_loop(ctx: Context, args: list) -> str:
    """
    Iterate over element-wise pairs from multiple lists (stops at shortest).

    Usage:
        zip(template, var_names, list1, list2, ...)
        zip(template, var_names, list1, list2, ..., sep)

    If the last argument evaluates to a string that does NOT start with '[',
    it is treated as the join separator.

    Args:
        args[0]: Template (AST, evaluated per iteration)
        args[1]: "[name1, name2, ...]" variable names
        args[2:]: "[item1, item2, ...]" value lists
        args[-1] (optional): separator string between iterations

    Returns:
        All template evaluations joined by the separator (default: "").
    """
    if len(args) < 3:
        raise PcoreError(
            "zip() requires at least 3 arguments: zip(template, var_names, list1, ...)"
        )

    template = args[0]
    var_names = read_str_list(ctx.evaluate(args[1]))
    list_args = args[2:]

    # Detect optional separator: last arg is a plain string (not a list)
    sep = ""
    last_evaluated = ctx.evaluate(list_args[-1])
    if not last_evaluated.startswith("["):
        sep = last_evaluated
        list_args = list_args[:-1]

    lists = [read_str_list(ctx.evaluate(a)) for a in list_args]

    if len(var_names) < len(lists):
        raise PcoreError(
            f"zip(): not enough variable names. "
            f"Got {len(var_names)} names {var_names}, need {len(lists)} for {len(lists)} lists."
        )

    if not lists:
        return ""

    result_parts: list[str] = []

    for combo in zip(*lists):
        ctx.invalidate_cache()

        saved: dict[str, str | None] = {}
        try:
            for var_name, value in zip(var_names, combo):
                saved[var_name] = ctx.variables.get(var_name)
                ctx.variables[var_name] = value
            result_parts.append(ctx.evaluate(template))
        finally:
            for var_name, old_val in saved.items():
                if old_val is None:
                    ctx.variables.pop(var_name, None)
                else:
                    ctx.variables[var_name] = old_val

    return sep.join(result_parts)


@pcore_function("sv")
def set_variable(ctx: Context, args: list) -> str:
    """
    Set a variable for use in subsequent expressions.
    Usage: sv(name, value)

    Returns empty string (side-effect only).
    """
    if len(args) < 2:
        raise PcoreError("sv() requires 2 arguments: sv(name, value)")
    name = ctx.evaluate(args[0])
    value = ctx.evaluate(args[1])
    ctx.variables[name] = value
    ctx.invalidate_cache()
    return ""


@pcore_function("join")
def join(ctx: Context, args: list) -> str:
    """
    Join evaluated arguments with a separator.
    Usage: join(sep, item1, item2, ...)
    """
    if len(args) < 2:
        raise PcoreError("join() requires at least 2 arguments: join(sep, item1, ...)")
    sep = ctx.evaluate(args[0])
    items = [ctx.evaluate(a) for a in args[1:]]
    return sep.join(items)


@pcore_function("indent")
def indent(ctx: Context, args: list) -> str:
    """
    Indent each line of the text.

    Usage:
        indent($template$, 1)       → adds 1 tab to each line
        indent($template$, 2)       → adds 2 tabs to each line
        indent($template$, "    ")  → adds 4 spaces to each line

    Args:
        args[0]: text (evaluated)
        args[1]: indent level (int = number of tabs, or str = literal prefix)

    Returns:
        Text with each line prefixed by the indent.
    """
    if len(args) < 2:
        raise PcoreError("indent() requires 2 arguments: indent(text, level)")

    text = ctx.evaluate(args[0])
    level = ctx.evaluate(args[1])

    # Determine the indent string
    if level.isdigit():
        prefix = "\t" * int(level)
    else:
        prefix = level  # use literal string as prefix

    # Apply to each line (don't indent empty lines)
    lines = text.split("\n")
    indented = []
    for line in lines:
        if line.strip():
            indented.append(prefix + line)
        else:
            indented.append(line)

    return "\n".join(indented)