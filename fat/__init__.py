"""Check claims against pinned data."""

__version__ = "0.6.0"
__all__ = ["certificate", "compile_fat", "evaluate"]


def evaluate(path, withdraw=()):
    from .engine import evaluate as run

    return run(path, withdraw)


def compile_fat(text, filename="<input>"):
    from .language import compile_fat as parse

    return parse(text, filename)


from .certificate import certificate
