# pcore

Template engine with DAG (Directed Acyclic Graph) semantics for procedural text generation.

Define named nodes in `.pcore` files, connect them via references, call functions, and evaluate the graph to produce output strings.

## Installation

```bash
pip install -e .
```

For development (includes pytest):

```bash
pip install -e ".[dev]"
```

## Quick Start

### Write a `.pcore` file

```
$$greeting$$
Hello

$$name$$
World

$$out$$
$greeting$ $name$!
```

### Run it

```bash
pcore examples/test.pcore --print
```

Output:

```
Hello World!
```

### Watch mode (default)

```bash
pcore examples/test.pcore --print
```

Edits to the file trigger automatic re-evaluation.

### List nodes / functions

```bash
pcore examples/test.pcore --list-nodes
pcore examples/test.pcore --list-functions
```

### Use as a library

```python
from pcore.file_handler import FileHandler, OutputMode

fh = FileHandler(output_mode=OutputMode.PRINT)
fh.register_file("./examples/test.pcore")
fh.display_node = "out"
fh.start(block=False)  # single evaluation, no watching
```

## Syntax

| Syntax | Meaning | Example |
|--------|---------|---------|
| `$$name$$` | Node definition (line header) | `$$out$$` |
| `$name$` | Node reference | `$greeting$` |
| `@name` | Variable reference | `@count` |
| `fn(a, b)` | Function call | `l(x, y, z)` |
| `$$` | Literal `$` character | `$$5` |
| Everything else | Plain text | `Hello, World!` |

A node's content is everything between its `$$header$$` line and the next `$$header$$` (or end of file).

## Built-in Functions

| Function | Description | Example |
|----------|-------------|---------|
| `l(a, b, c)` | Create a list string | `l(chris, jette)` → `[chris,jette]` |
| `r(text, n)` | Repeat text n times | `r(ab, 3)` → `ababab` |
| `for(tpl, vars, l1, l2, ...)` | Cartesian product loop | See below |
| `zip(tpl, vars, l1, l2, ...)` | Element-wise pairing | See below |
| `sv(name, value)` | Set a variable | `sv(count, 42)` |
| `join(sep, a, b, ...)` | Join with separator | `join(-, x, y)` → `x-y` |

### `for` – Cartesian Product

```
$$names$$
l(chris, jette, Falk)

$$dirs$$
l(up, down)

$$tpl$$
$@name$ goes $@dir$

$$out$$
for($tpl$, [name, dir], $names$, $dirs$)
```

Produces 3×2 = 6 combinations.

### `zip` – Element-wise

Same interface as `for`, but pairs elements positionally and stops at the shortest list.

## Registering Custom Functions

```python
from pcore.context import pcore_function, Context

@pcore_function("shout")
def shout(ctx: Context, args: list) -> str:
    text = ctx.evaluate(args[0])
    return text.upper() + "!!!"
```

Now available in `.pcore` files as `shout($node$)`.

## Project Structure

```
pcore/
├── pcore/
│   ├── __init__.py
│   ├── errors.py          # Exception hierarchy
│   ├── ast_nodes.py       # AST dataclasses
│   ├── parser.py          # Expression parser
│   ├── context.py         # Evaluation context + engine
│   ├── functions.py       # Built-in functions
│   ├── file_handler.py    # File I/O + watching
│   └── cli.py             # Command-line interface
├── examples/
│   └── test.pcore
├── tests/
│   ├── test_parser.py
│   └── test_evaluate.py
└── pyproject.toml
```

## Development

```bash
# Run tests
pytest tests/ -v

# Run with debug output
pcore examples/test.pcore --print -v
```

## License

MIT
