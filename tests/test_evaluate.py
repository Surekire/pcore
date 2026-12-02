"""Tests for the pcore evaluator and context."""

import pytest
from pcore.context import Context, pcore_function, FUNCTIONS
from pcore.errors import (
    NodeNotFoundError, VariableNotFoundError,
    FunctionNotFoundError, CircularReferenceError, PcoreError,
)
import pcore.functions  # noqa: F401


@pytest.fixture
def ctx():
    """Fresh context with standard functions registered."""
    return Context()


class TestNodeEvaluation:
    def test_text_node(self, ctx):
        ctx.register_node("a", "hello")
        assert ctx.get_node_output("a") == "hello"

    def test_node_ref(self, ctx):
        ctx.register_node("a", "world")
        ctx.register_node("b", "hello $a$")
        assert ctx.get_node_output("b") == "hello world"

    def test_missing_node(self, ctx):
        ctx.register_node("a", "test")
        with pytest.raises(NodeNotFoundError, match="'missing' not found"):
            ctx.get_node_output("missing")

    def test_circular_reference(self, ctx):
        ctx.register_node("a", "$b$")
        ctx.register_node("b", "$a$")
        with pytest.raises(CircularReferenceError):
            ctx.get_node_output("a")


class TestVariables:
    def test_variable_ref(self, ctx):
        ctx.variables["x"] = "42"
        ctx.register_node("a", "answer: @x")
        assert ctx.get_node_output("a") == "answer: 42"

    def test_missing_variable(self, ctx):
        ctx.register_node("a", "value: @nonexistent")
        with pytest.raises(VariableNotFoundError, match="@nonexistent"):
            ctx.get_node_output("a")

    def test_sv_function(self, ctx):
        ctx.register_node("a", "sv(myvar, hello)")
        ctx.register_node("b", "result: @myvar")
        assert ctx.get_node_output("b") == "result: hello"


class TestFunctions:
    def test_l_function(self, ctx):
        ctx.register_node("a", "l(chris, jette, Falk)")
        assert ctx.get_node_output("a") == "[chris,jette,Falk]"

    def test_r_function(self, ctx):
        ctx.register_node("a", "r(ab, 3)")
        assert ctx.get_node_output("a") == "ababab"

    def test_join_function(self, ctx):
        ctx.register_node("a", "join(-, x, y, z)")
        assert ctx.get_node_output("a") == "x-y-z"


class TestForLoop:
    def test_basic_for(self, ctx):
        ctx.register_node("names", "l(a, b, c)")
        ctx.register_node("dirs", "l(up, down)")
        ctx.register_node("tpl", "[$@n$, @d$]")
        ctx.register_node("out", "for($tpl$, [n, d], $names$, $dirs$)")
        result = ctx.get_node_output("out")
        # cartesian product: 3 × 2 = 6 items
        assert result == "[a, up][a, down][b, up][b, down][c, up][c, down]"

    def test_for_with_cache_invalidation(self, ctx):
        """
        Critical test: the cache must be invalidated between for-iterations.
        If node 'val' depends on @x, each iteration must see the updated @x.
        """
        ctx.register_node("vals", "l(1, 2, 3)")
        ctx.register_node("val", "@x")
        ctx.register_node("out", "for($val$, [x], $vals$)")
        result = ctx.get_node_output("out")
        assert result == "123"

    def test_nested_for_scope(self, ctx):
        """Nested for-loops should not corrupt outer variable state."""
        ctx.register_node("inner_list", "l(p, q)")
        ctx.register_node("outer_list", "l(1, 2)")
        ctx.register_node("inner", "for($inner_tpl$, [y], $inner_list$)")
        ctx.register_node("inner_tpl", "@x@y")
        ctx.register_node("out", "for($inner$, [x], $outer_list$)")
        result = ctx.get_node_output("out")
        # outer x=1: inner → "1p1q", outer x=2: inner → "2p2q"
        assert result == "1p1q2p2q"


class TestZipFunction:
    def test_basic_zip(self, ctx):
        ctx.register_node("a", "l(1, 2, 3)")
        ctx.register_node("b", "l(x, y)")
        ctx.register_node("tpl", "@i-@j")
        ctx.register_node("out", "zip($tpl$, [i, j], $a$, $b$)")
        result = ctx.get_node_output("out")
        # zip stops at shortest: min(3, 2) = 2
        assert result == "1-x2-y"


class TestReadStrList:
    def test_basic(self):
        from pcore.functions import read_str_list
        assert read_str_list("[a, b, c]") == ["a", "b", "c"]

    def test_no_brackets(self):
        from pcore.functions import read_str_list
        assert read_str_list("a, b, c") == ["a", "b", "c"]

    def test_empty(self):
        from pcore.functions import read_str_list
        assert read_str_list("[]") == []

    def test_single(self):
        from pcore.functions import read_str_list
        assert read_str_list("[a]") == ["a"]

    def test_whitespace(self):
        from pcore.functions import read_str_list
        assert read_str_list("[  a  ,  b  ]") == ["a", "b"]