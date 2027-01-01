"""The public build excludes the design module entirely."""
from importlib.util import find_spec

AUTHOR = find_spec("wj5666619.media.image.border_design") is not None
