"""Opt-in Unicode scientific-notation normalization.

This module is intentionally separate from the frozen validator in
``validation/checks.py``. It recovers numeric literals emitted with
typographic characters such as ``"3.42·10−6"`` or ``"1.0×10−4"`` by
mapping them to strict ASCII float syntax (``"3.42e-6"``, ``"1.0e-4"``).

Safety rules:
- Normalization is conservative: only strings that unambiguously match a
  single decimal or scientific-notation literal are rewritten. Anything
  else is returned unchanged.
- No digits are fabricated or inferred; exponents must be present in the
  input (as a sign after ``10`` or as a superscript run).
- The raw input string is never mutated; callers must preserve it
  separately (e.g. ``raw_value_text``) when storing a normalized value.
"""

from __future__ import annotations

import math
import re
import unicodedata

_SUPERSCRIPT_CHARS = {
    "\u2070": "0",
    "\u00b9": "1",
    "\u00b2": "2",
    "\u00b3": "3",
    "\u2074": "4",
    "\u2075": "5",
    "\u2076": "6",
    "\u2077": "7",
    "\u2078": "8",
    "\u2079": "9",
    "\u207a": "+",
    "\u207b": "-",
}

_MINUS_CHARS = {"\u2212", "\u2013", "\u2014", "\u2010", "\u2011"}
_MULTIPLICATION_CHARS = {"\u00b7", "\u22c5", "\u00d7", "\u2219"}

_DECIMAL = r"(?:\d+(?:\.\d*)?|\.\d+)"
_SIMPLE_RE = re.compile(rf"[+-]?{_DECIMAL}(?:[eE][+-]?\d+)?")
_MULT_RE = re.compile(
    rf"(?P<coeff>[+-]?{_DECIMAL})\s*\*\s*10"
    r"(?:\s*(?P<caret>\^|\*\*)\s*(?P<exp_caret>[+-]?\d+)"
    r"|\s*(?P<exp_plain>[+-]\d+))"
)


def _ascii_char_map(text: str) -> str:
    """Translate typographic numeric characters to ASCII-like markers."""
    out: list[str] = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in _SUPERSCRIPT_CHARS:
            # Collapse a superscript run into an explicit "^..." exponent.
            start = i
            while i < len(text) and text[i] in _SUPERSCRIPT_CHARS:
                i += 1
            out.append("^" + "".join(_SUPERSCRIPT_CHARS[c] for c in text[start:i]))
            continue
        if unicodedata.category(ch) == "Nd":
            out.append(str(unicodedata.decimal(ch)))
        elif ch in _MINUS_CHARS:
            out.append("-")
        elif ch in _MULTIPLICATION_CHARS:
            out.append("*")
        elif ch.isspace():
            out.append(" ")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _canonical_literal(raw: str) -> str | None:
    """Return canonical ASCII literal, or None if ``raw`` is not one."""
    mapped = _ascii_char_map(raw).strip()
    if not mapped:
        return None
    if _SIMPLE_RE.fullmatch(mapped):
        return mapped
    match = _MULT_RE.fullmatch(mapped)
    if match is None:
        return None
    coeff = match.group("coeff")
    exponent = match.group("exp_caret")
    if exponent is None:
        exponent = match.group("exp_plain")
    return f"{coeff}e{exponent}"


def normalize_numeric_text(raw: str) -> str:
    """Normalize a Unicode numeric literal to ASCII scientific syntax.

    Returns the original string unchanged when it does not match a strict
    decimal/scientific-notation pattern; never fabricates digits.
    """
    if not isinstance(raw, str):
        raise TypeError("normalize_numeric_text expects a string")
    canonical = _canonical_literal(raw)
    return canonical if canonical is not None else raw


def parse_numeric_value(raw: str) -> float | None:
    """Parse ``raw`` only if normalization yields a finite numeric literal."""
    if not isinstance(raw, str):
        return None
    canonical = _canonical_literal(raw)
    if canonical is None:
        return None
    try:
        value = float(canonical)
    except ValueError:
        return None
    if not math.isfinite(value):
        return None
    return value
