import warnings

import pytest

from deprecated_params import (
    DuplicateParamError,
    deprecated_params,
    renamed_param,
)


# should carry w x y
def test_deprecated_param() -> None:
    @deprecated_params(["x"], "is deprecated")
    def my_func(w: int, *, x: int = 0, y: int = 0) -> None:
        pass

    with pytest.warns(DeprecationWarning, match='Parameter "x" is deprecated'):
        my_func(0, x=0)


def test_single_deprecated_param() -> None:
    @deprecated_params("x", "is deprecated")
    def my_func(w: int, *, x: int = 0, y: int = 0) -> None:
        pass

    with pytest.warns(DeprecationWarning, match='Parameter "x" is deprecated'):
        my_func(0, x=0)


def test_no_warn_if_deprecated_parameter_not_passed() -> None:
    @deprecated_params("x", "is deprecated")
    def my_func(w: int, *, x: int = 0, y: int = 0) -> None:
        pass

    # Do not raise or print a warning when X is not passed...
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        my_func(1, y=0)


def test_deprecated_param_removed_in() -> None:
    @deprecated_params(["x"], "is deprecated", removed_in={"x": (0, 1, 5)})
    def my_func(w: int, *, x: int = 0, y: int = 0) -> None:
        pass

    with pytest.warns(
        DeprecationWarning,
        match=r"Parameter \"x\" is deprecated \[Removed In\: 0.1.5\]",
    ):
        my_func(0, x=0)


def test_deprecated_params_dunder_attribute() -> None:
    @deprecated_params(["x"], "is deprecated", removed_in={"x": (0, 1, 5)})
    def my_func(w: int, *, x: int = 0, y: int = 0) -> None:
        pass

    assert getattr(my_func, "__deprecated_params__") == {
        "x": 'Parameter "x" is deprecated [Removed In: 0.1.5]'
    }


# Since 0.2.0 we no longer repeat warnings once. We do it
# so that developers are more willing to remove specific keyword parameters
def test_deprecated_param_repeat_twice() -> None:
    @deprecated_params(["x"], "is deprecated", removed_in={"x": (0, 1, 5)})
    def my_func(w: int, *, x: int = 0, y: int = 0) -> None:
        pass

    with pytest.warns(
        DeprecationWarning,
        match=r"Parameter \"x\" is deprecated \[Removed In\: 0.1.5\]",
    ):
        my_func(0, x=0)

    with pytest.warns(
        DeprecationWarning,
        match=r"Parameter \"x\" is deprecated \[Removed In\: 0.1.5\]",
    ):
        my_func(0, x=0)


def test_class_wrapper_and_kw_display_disabled() -> None:
    @deprecated_params(["foo"], "foo is deprecated", display_kw=False)
    class MyClass:
        def __init__(self, spam: str, *, foo: str | None = None):
            self.spam = spam
            self.foo = foo

    mc = MyClass("spam")
    assert mc.spam == "spam"
    assert mc.foo is None

    with pytest.warns(DeprecationWarning, match="foo is deprecated"):
        MyClass("spam", foo="foo")


def test_class_wrapper_and_kw_display_disabled_one_param() -> None:
    @deprecated_params("foo", "foo is deprecated", display_kw=False)
    class MyClass:
        def __init__(self, spam: str, *, foo: str | None = None):
            self.spam = spam
            self.foo = foo

    mc = MyClass("spam")
    assert mc.spam == "spam"
    assert mc.foo is None

    with pytest.warns(DeprecationWarning, match="foo is deprecated"):
        MyClass("spam", foo="foo")


# There was nothing sillier than this...
class TornadoWarning(DeprecationWarning):
    pass


def test_dataclasses_with_wrapper_message_dicts_custom_warning() -> None:
    from dataclasses import dataclass, field

    @deprecated_params(
        ["foo", "spam"],
        {"foo": "got foo", "spam": "got spam"},
        display_kw=False,
        category=TornadoWarning,
    )
    @dataclass
    class Class:
        foo: str | None = field(kw_only=True, default=None)
        spam: str | None = field(kw_only=True, default=None)

    with pytest.warns(TornadoWarning, match="got foo"):
        Class(foo="foo")

    with pytest.warns(TornadoWarning, match="got spam"):
        Class(spam="foo")

    # Do Not raise if class doesn't pass a deprecated parameter
    with warnings.catch_warnings():
        warnings.simplefilter(action="error")
        Class()


def test_deprecated_params_shouldnt_subclass() -> None:
    with pytest.raises(TypeError):
        # We want this to Fail on TypeError because
        # deprecated_params is now wrapped in a Final
        # metaclass to prevent subclassing...
        class deprecated_mess(deprecated_params):  # type: ignore[misc]
            pass


def test_rename_wrapper() -> None:

    @renamed_param("old_b", "b")
    def func(a: int, b: int | None = None, *, old_b: int | None = None) -> int:
        assert old_b is None, "rename movement didn't work"
        return a + (b or 0)

    with pytest.warns(
        DeprecationWarning, match='Parameter "old_b" has been renamed to "b"'
    ):
        result = func(1, old_b=2)
        assert result == 3

    # test normally zero replacement done.
    assert func(2, 3) == 5


def test_rename_wrapper_new_name_is_positional() -> None:
    @renamed_param("old_b", "b")
    def func(a: int, b: int | None, *, old_b: int | None = None) -> int:
        assert old_b is None, "rename movement didn't work"
        return a + (b or 0)

    with pytest.warns(
        DeprecationWarning, match='Parameter "old_b" has been renamed to "b"'
    ):
        result = func(1, old_b=2)  # type: ignore[call-arg]
        assert result == 3

    # test normally zero replacement done.
    assert func(2, 3) == 5


def test_rename_wrapper_error() -> None:
    @renamed_param("old_b", "b")
    def func(a: int, b: int | None, *, old_b: int | None = None) -> int:
        assert old_b is None, "rename movement didn't work"
        return a + (b or 0)

    with pytest.raises(DuplicateParamError):
        func(1, b=2, old_b=3)

    # Let python take over if we didn't catch it ourselves.
    with pytest.raises(TypeError):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=DeprecationWarning)
            func(1, 2, old_b=3)


# Coverage is already provided through the deprecated_params class.
def test_rename_wrapper_custom_warnings() -> None:

    @renamed_param("old_b", "b", category=TornadoWarning)
    def func(a: int, b: int | None = None, *, old_b: int | None = None) -> int:
        assert old_b is None, "rename movement didn't work"
        return a + (b or 0)

    with pytest.warns(
        TornadoWarning, match='Parameter "old_b" has been renamed to "b"'
    ):
        result = func(1, old_b=2)
        assert result == 3

    # test normally zero replacement done.
    assert func(2, 3) == 5


def test_rename_wrapper_default_warning() -> None:

    @renamed_param(
        "old_b", "b", category=TornadoWarning, default_message="Removed"
    )
    def func(a: int, b: int | None = None, *, old_b: int | None = None) -> int:
        assert old_b is None, "rename movement didn't work"
        return a + (b or 0)

    with pytest.warns(TornadoWarning, match="Removed"):
        result = func(1, old_b=2)
        assert result == 3

    # test normally zero replacement done.
    assert func(2, 3) == 5
