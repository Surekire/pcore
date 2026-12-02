"""
Parser for pcore expressions.

Grammar (informal):
    expression  := part+
    part        := node_ref | var_ref | func_call | text
    node_ref    := '$' identifier '$'
    var_ref     := '@' identifier
    func_call   := identifier '(' arg_list ')'
    arg_list    := arg (',' arg)*
    arg         := expression
    text        := any other character(s)

Special:
    '$$' in text context produces a literal '$'
"""

from pcore.ast_nodes import Text, NodeRef, VariableRef, FunctionCall, Concat, Expression
from pcore.errors import ParseError


class Parser:
    """Char-by-char parser for pcore expression syntax."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def _peek(self, offset: int = 0) -> str | None:
        """Look at character at current position + offset without consuming."""
        idx = self.pos + offset
        if idx < len(self.text):
            return self.text[idx]
        return None

    def _next(self) -> str:
        """Consume and return the current character."""
        ch = self.text[self.pos]
        self.pos += 1
        return ch

    def _skip_whitespace(self) -> None:
        """Consume spaces and tabs (not newlines)."""
        while self.pos < len(self.text) and self.text[self.pos] in (" ", "\t"):
            self.pos += 1

    def parse_expression(
        self,
        stop_at_comma: bool = False,
        stop_at_paren: bool = False,
    ) -> Expression:
        """
        Parse an expression from the current position.

        Args:
            stop_at_comma: Stop when encountering ',' at bracket depth 0.
            stop_at_paren: Stop when encountering ')' at bracket depth 0.

        Returns:
            An AST node (Text, NodeRef, VariableRef, FunctionCall, or Concat).
        """
        parts: list[Expression] = []
        text_buf: list[str] = []
        bracket_depth = 0  # tracks [ ] nesting

        def _flush_text():
            if text_buf:
                parts.append(Text("".join(text_buf)))
                text_buf.clear()

        while self.pos < len(self.text):
            ch = self.text[self.pos]

            # --- Stop conditions (only at bracket depth 0) ---
            if bracket_depth == 0:
                if stop_at_comma and ch == ",":
                    break
                if stop_at_paren and ch == ")":
                    break

            # --- Square bracket depth tracking ---
            if ch == "[":
                bracket_depth += 1
                text_buf.append(ch)
                self.pos += 1
                continue
            if ch == "]":
                bracket_depth -= 1
                if bracket_depth < 0:
                    raise ParseError("Unexpected ']' without matching '['", self.pos)
                text_buf.append(ch)
                self.pos += 1
                continue

            # --- Node reference: $id$ (or $$ for escaped literal $) ---
            if ch == "$":
                if self._peek(1) == "$":
                    # Escaped dollar: $$ → literal $
                    _flush_text()
                    text_buf.append("$")
                    self.pos += 2
                    continue

                _flush_text()
                self.pos += 1  # consume opening $
                node_id: list[str] = []
                while self.pos < len(self.text) and self.text[self.pos] != "$":
                    node_id.append(self.text[self.pos])
                    self.pos += 1

                if self.pos >= len(self.text):
                    raise ParseError(
                        f"Unterminated node reference: '${''.join(node_id)}'",
                        self.pos - len(node_id),
                    )

                self.pos += 1  # consume closing $

                if not node_id:
                    raise ParseError("Empty node reference: '$$'", self.pos - 2)

                parts.append(NodeRef("".join(node_id)))
                continue

            # --- Variable reference: @name ---
            if ch == "@":
                _flush_text()
                self.pos += 1  # consume @
                name: list[str] = []
                while self.pos < len(self.text):
                    c = self.text[self.pos]
                    if c.isalnum() or c == "_":
                        name.append(c)
                        self.pos += 1
                    else:
                        break

                if not name:
                    raise ParseError("Empty variable reference: '@'", self.pos - 1)

                parts.append(VariableRef("".join(name)))
                continue

            # --- Identifier (potential function call or plain text) ---
            if ch.isalpha() or ch == "_":
                _flush_text()
                ident: list[str] = []
                while self.pos < len(self.text):
                    c = self.text[self.pos]
                    if c.isalnum() or c == "_":
                        ident.append(c)
                        self.pos += 1
                    else:
                        break

                ident_str = "".join(ident)

                # Check for function call: identifier immediately followed by '('
                if self.pos < len(self.text) and self.text[self.pos] == "(":
                    self.pos += 1  # consume (
                    args = self._parse_args()
                    parts.append(FunctionCall(ident_str, args))
                else:
                    parts.append(Text(ident_str))
                continue

            # --- Escape sequences: \n, \t, \\, \$ ---
            if ch == "\\" and self.pos + 1 < len(self.text):
                next_ch = self.text[self.pos + 1]
                escape_map = {
                    "n": "\n",
                    "t": "\t",
                    "\\": "\\",
                    "$": "$",
                }
                if next_ch in escape_map:
                    text_buf.append(escape_map[next_ch])
                    self.pos += 2
                    continue

            # --- Regular text character ---
            text_buf.append(ch)
            self.pos += 1

        _flush_text()

        if not parts:
            return Text("")
        if len(parts) == 1:
            return parts[0]

        # Merge adjacent Text nodes
        merged: list[Expression] = []
        for part in parts:
            if isinstance(part, Text) and merged and isinstance(merged[-1], Text):
                merged[-1].value += part.value
            else:
                merged.append(part)

        if len(merged) == 1:
            return merged[0]
        return Concat(merged)

    def _parse_args(self) -> list[Expression]:
        """
        Parse a comma-separated list of function arguments.
        Expects to be called right after consuming '('.
        Consumes the closing ')' before returning.
        """
        args: list[Expression] = []
        self._skip_whitespace()

        # Empty argument list: ()
        if self.pos < len(self.text) and self.text[self.pos] == ")":
            self.pos += 1
            return []

        while True:
            arg = self.parse_expression(stop_at_comma=True, stop_at_paren=True)
            args.append(arg)

            self._skip_whitespace()

            if self.pos >= len(self.text):
                raise ParseError("Unterminated function call: missing ')'", self.pos)

            ch = self.text[self.pos]
            if ch == ",":
                self.pos += 1
                self._skip_whitespace()
            elif ch == ")":
                self.pos += 1
                break
            else:
                raise ParseError(
                    f"Unexpected character in function arguments: {ch!r}",
                    self.pos,
                )

        return args


def parse(text: str) -> Expression:
    """Convenience function: parse a full expression string."""
    return Parser(text).parse_expression()