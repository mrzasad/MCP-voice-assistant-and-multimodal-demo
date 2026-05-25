"""
patches.py — import this FIRST in app.py.

Blocks torch/transformers from loading (langchain_core pulls them in
unconditionally for an optional token counter). Uses a proper stub class
so Streamlit's file watcher doesn't choke on it.
"""

import sys
import types


class _Stub(types.ModuleType):
    """A do-nothing module that satisfies hasattr/getattr without errors."""
    __file__    = None
    __path__    = []
    __spec__    = None

    def __getattr__(self, _):
        return None

    def __call__(self, *a, **kw):
        return None


_BLOCK = [
    "transformers",
    "transformers.utils",
    "transformers.utils.versions",
    "transformers.utils.generic",
    "torch",
    "torch.utils",
    "torch.utils._pytree",
]

for _name in _BLOCK:
    if _name not in sys.modules:
        sys.modules[_name] = _Stub(_name)