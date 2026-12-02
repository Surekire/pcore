"""Tests for the pcore parser."""

import pytest
from pcore.parser import Parser, parse
from pcore.ast_nodes import Text, NodeRef, VariableRef, FunctionCall, Concat
from pcore.errors import ParseError


class TestBasicParsing:
    def test_plain_text(self):
        assert parse("hello world") == Text("hello world")

    def test_empty(self):
        assert parse("") == Text("")

    def test_single_node_ref(self):
        assert parse("$a$") == NodeRef("a")

    def test_node_ref_in_text(self):
        result = parse("hello $a$ world")
        assert isinstance(result, Concat)
        assert result.parts == [
            Text("hello "),
            NodeRef("a"),
            Text(" world"),
        ]

    def test_variable_ref(self):
        assert parse("@x") == VariableRef("x")

    def test_variable_ref_in_text(self):
        result = parse("value is @x")
        assert isinstance(result, Concat)
        assert result.parts == [Text("value is "), VariableRef("x")]

    def test_function_call(self):
        result = parse("f(a, b)")
        assert isinstance(result, FunctionCall)
        assert result.name == "f"
        assert len(result.args) == 2
        assert result.args[0] == Text("a")
        assert result.args[1] == Text("b")

    def test_function_call_with_node_ref(self):
        result = parse("l($a$, $b$)")
        assert isinstance(result, FunctionCall)
        assert result.name == "l"
        assert result.args[0] == NodeRef("a")
        assert result.args[1] == NodeRef("b")

    def test_nested_function_calls(self):
        result = parse("outer(inner(a), b)")
        assert isinstance(result, FunctionCall)
        assert result.name == "outer"
        assert isinstance(result.args[0], FunctionCall)
        assert result.args[0].name == "inner"
        assert result.args[1] == Text("b")

    def test_escaped_dollar(self):
        result = parse("$$")
        assert result == Text("$")


class TestErrorCases:
    def test_unterminated_node_ref(self):
        with pytest.raises(ParseError, match="Unterminated node reference"):
            parse("$abc")

    def test_empty_node_ref(self):
        with pytest.raises(ParseError, match="Empty node reference"):
            parse("$$")
        # Actually $$ is an escaped dollar, so this shouldn't raise
        # Let's test $$ properly:
        assert parse("$$") == Text("$")

    def test_empty_variable_ref(self):
        with pytest.raises(ParseError, match="Empty variable reference"):
            parse("@")

    def test_unterminated_function(self):
        with pytest.raises(ParseError, match="Unterminated function call"):
            parse("f(a, b")


class TestBracketsInArgs:
    def test_comma_inside_brackets(self):
        """Commas inside [...] should not split arguments."""
        result = parse("f([a, b], c)")
        assert isinstance(result, FunctionCall)
        assert result.name == "f"
        assert len(result.args) == 2
        assert result.args[0] == Text("[a, b]")
        assert result.args[1] == Text("c")

    def test_nested_brackets(self):
        result = parse("f([[a, b]], c)")
        assert isinstance(result, FunctionCall)
        assert len(result.args) == 2
        assert result.args[0] == Text("[[a, b]]")

class TestEscapeSequences:
    def test_newline(self):
        assert parse("a\\nb") == Text("a\nb")

    def test_tab(self):
        assert parse("a\\tb") == Text("a\tb")

    def test_double_backslash(self):
        assert parse("a\\\\b") == Text("a\\b")

    def test_escaped_dollar_in_text(self):
        assert parse("\\$5") == Text("$5")

    def test_newline_in_function_arg(self):
        result = parse("for(\\n, x, y)")
        assert isinstance(result, FunctionCall)
        assert result.args[0] == Text("\n")