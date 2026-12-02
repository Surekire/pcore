"""Command-line interface for pcore."""

import argparse
import sys

from pcore.file_handler import FileHandler, OutputMode, UpdateMode
import pcore.functions  # noqa: F401 – registers built-in functions


def main():
    parser = argparse.ArgumentParser(
        prog="pcore",
        description="pcore – Template engine with DAG semantics",
    )
    parser.add_argument(
        "files",
        nargs="+",
        help="One or more .pcore files to process",
    )
    parser.add_argument(
        "-n", "--node",
        default="out",
        help="Display node to evaluate (default: 'out')",
    )
    parser.add_argument(
        "-o", "--output",
        default=None,
        help="Output file path (default: pcore_output.txt)",
    )
    parser.add_argument(
        "--print",
        action="store_true",
        help="Print to stdout instead of writing to file",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Watch files for changes and re-evaluate (default: on)",
    )
    parser.add_argument(
        "--no-watch",
        action="store_true",
        help="Single evaluation, no file watching",
    )
    parser.add_argument(
        "--list-nodes",
        action="store_true",
        help="List all nodes in the file(s) and exit",
    )
    parser.add_argument(
        "--list-functions",
        action="store_true",
        help="List all registered functions and exit",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print AST dump for each node",
    )

    args = parser.parse_args()

    # List functions
    if args.list_functions:
        from pcore.context import FUNCTIONS
        print("Registered functions:")
        for name in sorted(FUNCTIONS.keys()):
            fn = FUNCTIONS[name]
            doc = (fn.__doc__ or "").strip().split("\n")[0]
            print(f"  {name:12s} {doc}")
        return

    # Set up handler
    output_mode = OutputMode.PRINT if args.print else OutputMode.FILE
    output_path = args.output or "pcore_output.txt"

    fh = FileHandler(
        output_path=output_path,
        output_mode=output_mode,
        update_mode=UpdateMode.ON_SAVE,
    )

    for file_path in args.files:
        fh.register_file(file_path)

    fh.display_node = args.node

    # List nodes
    if args.list_nodes:
        fh._parse_all()
        print(f"Nodes in {', '.join(args.files)}:")
        for name, ast in fh.ctx.nodes.items():
            print(f"  {name}")
            if args.verbose:
                from pcore.ast_nodes import dump
                dump(ast, indent=1)
        return

    # Run
    block = not args.no_watch
    try:
        fh.start(block=block)
    except FileNotFoundError as e:
        print(f"[pcore] Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[pcore] Error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()