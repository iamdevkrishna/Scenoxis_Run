"""
ui/math_renderer.py
Pure-Python + PySide6 (QPainter / Cambria Math) LaTeX math renderer.

Extracts math expressions from LLM markdown BEFORE markdown-to-HTML conversion
so Python-Markdown never eats backslashes (e.g. \\(, \\[, \\{), renders each
formula into a crisp high-DPI transparent PNG using Qt's Cambria Math font and
a TeX-style box-model layout engine, and returns HTML ready for QTextBrowser.
"""
from __future__ import annotations

import base64
import logging
import math
import re
from dataclasses import dataclass, field
from typing import Callable, Optional

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
)

log = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Symbol & command tables
# ─────────────────────────────────────────────────────────────────────────────

_SYMBOLS: dict[str, str] = {
    # Lowercase Greek
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
    "epsilon": "ϵ", "varepsilon": "ε", "zeta": "ζ", "eta": "η",
    "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
    "pi": "π", "varpi": "ϖ", "rho": "ρ", "varrho": "ϱ",
    "sigma": "σ", "varsigma": "ς", "tau": "τ", "upsilon": "υ",
    "phi": "ϕ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    # Uppercase Greek (upright in math)
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ",
    "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Upsilon": "Υ",
    "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    # Calculus & big operators
    "nabla": "∇", "partial": "∂", "infty": "∞", "prime": "′",
    "sum": "∑", "prod": "∏", "coprod": "∐",
    "int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮",
    "bigcup": "⋃", "bigcap": "⋂", "bigoplus": "⨁", "bigotimes": "⨂",
    # Relations
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥",
    "ne": "≠", "neq": "≠", "approx": "≈", "equiv": "≡",
    "sim": "∼", "simeq": "≃", "cong": "≅", "propto": "∝",
    "ll": "≪", "gg": "≫", "prec": "≺", "succ": "≻",
    "preceq": "⪯", "succeq": "⪰", "perp": "⊥", "parallel": "∥",
    "mid": "∣", "nmid": "∤", "models": "⊨", "vdash": "⊢", "dashv": "⊣",
    # Sets & logic
    "in": "∈", "notin": "∉", "ni": "∋",
    "subset": "⊂", "subseteq": "⊆", "subsetneq": "⊊",
    "supset": "⊃", "supseteq": "⊇", "supsetneq": "⊋",
    "cup": "∪", "cap": "∩", "setminus": "∖",
    "emptyset": "∅", "varnothing": "∅",
    "forall": "∀", "exists": "∃", "nexists": "∄",
    "neg": "¬", "lnot": "¬", "land": "∧", "lor": "∨",
    "implies": "⟹", "iff": "⟺", "therefore": "∴", "because": "∵",
    # Arrows
    "to": "→", "rightarrow": "→", "leftarrow": "←", "leftrightarrow": "↔",
    "Rightarrow": "⇒", "Leftarrow": "⇐", "Leftrightarrow": "⇔",
    "longrightarrow": "⟶", "longleftarrow": "⟵", "longleftrightarrow": "⟷",
    "mapsto": "↦", "longmapsto": "⟼",
    "uparrow": "↑", "downarrow": "↓", "updownarrow": "↕",
    "Uparrow": "⇑", "Downarrow": "⇓", "nearrow": "↗", "searrow": "↘",
    # Binary operators
    "cdot": "·", "times": "×", "div": "÷", "pm": "±", "mp": "∓",
    "ast": "∗", "star": "⋆", "circ": "∘", "bullet": "•",
    "oplus": "⊕", "otimes": "⊗", "odot": "⊙", "ominus": "⊖",
    "wedge": "∧", "vee": "∨", "dagger": "†", "ddagger": "‡",
    # Dots
    "dots": "…", "ldots": "…", "cdots": "⋯", "vdots": "⋮", "ddots": "⋱",
    # Delimiters & misc
    "langle": "⟨", "rangle": "⟩", "lfloor": "⌊", "rfloor": "⌋",
    "lceil": "⌈", "rceil": "⌉", "lbrace": "{", "rbrace": "}",
    "{": "{", "}": "}", "|": "‖", "%": "%", "$": "$", "&": "&",
    "_": "_", "#": "#", "hbar": "ℏ", "ell": "ℓ", "Re": "ℜ", "Im": "ℑ",
    "aleph": "ℵ", "wp": "℘", "angle": "∠", "triangle": "△",
    "degree": "°", "quad": "  ", "qquad": "    ",
}

# Commands that represent uppercase Greek or upright symbols (never italicized)
_UPRIGHT_SYMBOLS = {
    "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Upsilon",
    "Phi", "Psi", "Omega", "nabla", "partial", "infty", "prime",
    "sum", "prod", "coprod", "int", "iint", "iiint", "oint",
    "bigcup", "bigcap", "bigoplus", "bigotimes", "hbar", "Re", "Im", "aleph",
    "emptyset", "varnothing", "forall", "exists", "nexists",
}

_LARGE_OPS = {
    "sum", "prod", "coprod", "int", "iint", "iiint", "oint",
    "bigcup", "bigcap", "bigoplus", "bigotimes",
}

_LIMIT_FUNCS = {
    "lim", "limsup", "liminf", "sup", "inf", "max", "min", "argmax", "argmin",
}

_FUNCTIONS = _LIMIT_FUNCS | {
    "sin", "cos", "tan", "cot", "sec", "csc",
    "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh",
    "log", "ln", "lg", "exp", "det", "dim", "ker", "rank", "tr",
    "deg", "gcd", "lcm", "Pr", "mod", "bmod", "pmod", "arg",
    "diag", "sign", "softmax", "sigmoid", "relu", "ReLU",
}

_BINARY_REL_OPS = {
    "=", "+", "-", "−", "<", ">", "·", "×", "÷", "±", "∓", "≤", "≥", "≠",
    "≈", "≡", "∼", "≃", "≅", "∝", "≪", "≫", "∈", "∉", "∋", "⊂",
    "⊆", "⊃", "⊇", "∪", "∩", "∖", "→", "←", "↔", "⇒", "⇐", "⇔",
    "⟹", "⟺", "↦", "⊕", "⊗", "⊙", "∧", "∨",
}

_UNARY_CANDIDATES = {"+", "-", "−", "±", "∓"}

_BLACKBOARD_MAP = {
    "A": "𝔸", "B": "𝔹", "C": "ℂ", "D": "𝔻", "E": "𝔼", "F": "𝔽",
    "G": "𝔾", "H": "ℍ", "I": "𝕀", "J": "𝕁", "K": "𝕂", "L": "𝕃",
    "M": "𝕄", "N": "ℕ", "O": "𝕆", "P": "ℙ", "Q": "ℚ", "R": "ℝ",
    "S": "𝕊", "T": "𝕋", "U": "𝕌", "V": "𝕍", "W": "𝕎", "X": "𝕏",
    "Y": "𝕐", "Z": "ℤ", "1": "𝟙", "0": "𝟘",
}

_SCRIPT_MAP = {
    "A": "𝒜", "B": "ℬ", "C": "𝒞", "D": "𝒟", "E": "ℰ", "F": "ℱ",
    "G": "𝒢", "H": "ℋ", "I": "ℐ", "J": "𝒥", "K": "𝒦", "L": "ℒ",
    "M": "ℳ", "N": "𝒩", "O": "𝒪", "P": "𝒫", "Q": "𝒬", "R": "ℛ",
    "S": "𝒮", "T": "𝒯", "U": "𝒰", "V": "𝒱", "W": "𝒲", "X": "𝒳",
    "Y": "𝒴", "Z": "𝒵",
}

_SPACE_EMS: dict[str, float] = {
    ",": 0.16,
    ":": 0.22,
    ";": 0.28,
    "!": -0.10,
    "quad": 0.65,
    "qquad": 1.30,
    " ": 0.25,
}

_DELIM_ALIASES = {
    "(": "(", ")": ")", "[": "[", "]": "]",
    "\\{": "{", "\\}": "}", "{": "{", "}": "}",
    "|": "|", "\\|": "‖", "||": "‖",
    "\\langle": "⟨", "\\rangle": "⟩",
    "\\lfloor": "⌊", "\\rfloor": "⌋",
    "\\lceil": "⌈", "\\rceil": "⌉",
    ".": "",
}

_SIZE_COMMANDS = {"big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "biggl", "biggr", "Biggl", "Biggr"}

_ACCENT_COMMANDS = {"hat", "widehat", "bar", "overline", "tilde", "widetilde", "vec", "dot", "ddot", "underline"}

_FONT_COMMANDS = {
    "text": "text", "textrm": "upright", "mathrm": "upright", "operatorname": "upright",
    "mathbf": "bold", "boldsymbol": "bold_italic", "bm": "bold_italic",
    "mathit": "italic", "mathsf": "sans", "mathtt": "mono",
    "mathbb": "bb", "mathcal": "cal", "mathfrak": "upright",
}


# ─────────────────────────────────────────────────────────────────────────────
# Tokenizer
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class _Token:
    kind: str   # "cmd", "lbrace", "rbrace", "sub", "sup", "amp", "nl", "char", "space"
    val: str


def _tokenize(src: str) -> list[_Token]:
    tokens: list[_Token] = []
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        if ch in (" ", "\t", "\r", "\n"):
            while i < n and src[i] in (" ", "\t", "\r", "\n"):
                i += 1
            tokens.append(_Token("space", " "))
            continue
        if ch == "\\":
            if i + 1 >= n:
                i += 1
                continue
            nxt = src[i + 1]
            if nxt == "\\":
                tokens.append(_Token("nl", "\\\\"))
                i += 2
                continue
            if nxt in "{}|%,$&_#!;: ":
                tokens.append(_Token("cmd", nxt))
                i += 2
                continue
            j = i + 1
            while j < n and src[j].isalpha():
                j += 1
            if j == i + 1:
                tokens.append(_Token("cmd", src[i + 1]))
                i += 2
            else:
                tokens.append(_Token("cmd", src[i + 1 : j]))
                i = j
            continue
        if ch == "%":
            # LaTeX comment: skip until newline (escaped \% is handled above under '\')
            while i < n and src[i] != "\n":
                i += 1
            continue
        if ch == "{":
            tokens.append(_Token("lbrace", "{"))
        elif ch == "}":
            tokens.append(_Token("rbrace", "}"))
        elif ch == "_":
            tokens.append(_Token("sub", "_"))
        elif ch == "^":
            tokens.append(_Token("sup", "^"))
        elif ch == "&":
            tokens.append(_Token("amp", "&"))
        else:
            tokens.append(_Token("char", ch))
        i += 1
    return tokens


# ─────────────────────────────────────────────────────────────────────────────
# AST Nodes
# ─────────────────────────────────────────────────────────────────────────────

class _Node:
    pass


@dataclass
class SeqNode(_Node):
    items: list[_Node] = field(default_factory=list)


@dataclass
class SymNode(_Node):
    text: str
    style: str = "math"  # "math" | "upright" | "bold" | "bold_italic" | "text" | "mono" | "op"
    is_large_op: bool = False
    limits_mode: str = "auto"  # "auto" | "above_below" | "side"


@dataclass
class SpaceNode(_Node):
    em: float


@dataclass
class FracNode(_Node):
    num: _Node
    den: _Node
    has_bar: bool = True
    left_delim: str = ""
    right_delim: str = ""


@dataclass
class SqrtNode(_Node):
    radicand: _Node
    index: Optional[_Node] = None


@dataclass
class ScriptNode(_Node):
    base: _Node
    sub: Optional[_Node] = None
    sup: Optional[_Node] = None


@dataclass
class DelimNode(_Node):
    left: str
    inner: _Node
    right: str


@dataclass
class AccentNode(_Node):
    kind: str
    inner: _Node


@dataclass
class MatrixNode(_Node):
    rows: list[list[_Node]]
    left_delim: str = ""
    right_delim: str = ""
    align: str = "center"  # "center" | "left" | "aligned"


@dataclass
class StackNode(_Node):
    base: _Node
    above: Optional[_Node] = None
    below: Optional[_Node] = None


@dataclass
class BoxedNode(_Node):
    inner: _Node


# ─────────────────────────────────────────────────────────────────────────────
# Recursive-descent Parser
# ─────────────────────────────────────────────────────────────────────────────

class _Parser:
    def __init__(self, tokens: list[_Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset: int = 0) -> Optional[_Token]:
        idx = self.pos + offset
        return self.tokens[idx] if 0 <= idx < len(self.tokens) else None

    def next(self) -> Optional[_Token]:
        tok = self.peek()
        if tok is not None:
            self.pos += 1
        return tok

    def skip_spaces(self) -> None:
        while (tok := self.peek()) is not None and tok.kind == "space":
            self.pos += 1

    def parse(self, stop_cmds: set[str] | None = None, stop_rbrace: bool = False) -> _Node:
        items: list[_Node] = []
        while (tok := self.peek()) is not None:
            if stop_rbrace and tok.kind == "rbrace":
                break
            if stop_cmds and tok.kind == "cmd" and tok.val in stop_cmds:
                break
            if tok.kind in ("amp", "nl") and stop_cmds:
                break
            if tok.kind == "space":
                self.pos += 1
                continue
            atom = self._parse_scripted_atom()
            if atom is not None:
                items.append(atom)
        return items[0] if len(items) == 1 else SeqNode(items)

    def _parse_group_or_atom(self) -> _Node:
        self.skip_spaces()
        tok = self.peek()
        if tok is None:
            return SeqNode([])
        if tok.kind == "lbrace":
            self.pos += 1
            node = self.parse(stop_rbrace=True)
            if self.peek() and self.peek().kind == "rbrace":
                self.pos += 1
            return node
        node = self._parse_atom()
        return node if node is not None else SeqNode([])

    def _parse_raw_braced_text(self) -> str:
        """Read `{...}` as plain text (for \\text{...}, \\begin{env}, etc.)."""
        self.skip_spaces()
        tok = self.peek()
        if tok is None:
            return ""
        if tok.kind != "lbrace":
            self.pos += 1
            return tok.val
        self.pos += 1
        depth = 1
        parts: list[str] = []
        while (t := self.peek()) is not None and depth > 0:
            self.pos += 1
            if t.kind == "lbrace":
                depth += 1
                parts.append("{")
            elif t.kind == "rbrace":
                depth -= 1
                if depth > 0:
                    parts.append("}")
            elif t.kind == "cmd":
                if t.val in _SYMBOLS:
                    parts.append(_SYMBOLS[t.val])
                elif t.val in ("\\", " "):
                    parts.append(" ")
                else:
                    parts.append(t.val)
            else:
                parts.append(t.val)
        return "".join(parts)

    def _parse_optional_bracket(self) -> Optional[_Node]:
        self.skip_spaces()
        tok = self.peek()
        if tok is None or tok.kind != "char" or tok.val != "[":
            return None
        self.pos += 1
        items: list[_Node] = []
        depth = 0
        while (t := self.peek()) is not None:
            if t.kind == "char" and t.val == "[":
                depth += 1
            elif t.kind == "char" and t.val == "]":
                if depth == 0:
                    self.pos += 1
                    break
                depth -= 1
            elif t.kind == "rbrace":
                break
            if t.kind == "space":
                self.pos += 1
                continue
            atom = self._parse_scripted_atom()
            if atom is not None:
                items.append(atom)
        return items[0] if len(items) == 1 else SeqNode(items)

    def _parse_delim_token(self) -> str:
        self.skip_spaces()
        tok = self.next()
        if tok is None:
            return ""
        if tok.kind == "cmd":
            return _DELIM_ALIASES.get("\\" + tok.val, _DELIM_ALIASES.get(tok.val, tok.val))
        return _DELIM_ALIASES.get(tok.val, tok.val)

    def _parse_scripted_atom(self) -> Optional[_Node]:
        atom = self._parse_atom()
        if atom is None:
            return None
        sub: Optional[_Node] = None
        sup: Optional[_Node] = None
        limits_mode = getattr(atom, "limits_mode", "auto")
        while True:
            self.skip_spaces()
            tok = self.peek()
            if tok is None:
                break
            if tok.kind == "cmd" and tok.val in ("limits", "nolimits"):
                self.pos += 1
                limits_mode = "above_below" if tok.val == "limits" else "side"
                if isinstance(atom, SymNode):
                    atom.limits_mode = limits_mode
                continue
            if tok.kind == "sub":
                self.pos += 1
                sub = self._parse_group_or_atom()
            elif tok.kind == "sup":
                self.pos += 1
                sup = self._parse_group_or_atom()
            elif tok.kind == "char" and tok.val == "'":
                primes = ""
                while self.peek() and self.peek().kind == "char" and self.peek().val == "'":
                    self.pos += 1
                    primes += "′"
                pnode = SymNode(primes, style="upright")
                if sup is None:
                    sup = pnode
                else:
                    sup = SeqNode([sup, pnode])
            else:
                break
        if sub is not None or sup is not None:
            return ScriptNode(atom, sub=sub, sup=sup)
        return atom

    def _parse_atom(self) -> Optional[_Node]:
        self.skip_spaces()
        tok = self.peek()
        if tok is None:
            return None

        if tok.kind == "lbrace":
            self.pos += 1
            inner = self.parse(stop_rbrace=True)
            if self.peek() and self.peek().kind == "rbrace":
                self.pos += 1
            return inner

        if tok.kind == "rbrace":
            self.pos += 1
            return None

        if tok.kind in ("sub", "sup"):
            # Orphan sub/sup -> attach to empty base
            return SymNode("", style="upright")

        if tok.kind == "char":
            self.pos += 1
            ch = tok.val
            if ch.isdigit():
                # Collect multi-digit / decimal number
                num = ch
                while (n := self.peek()) is not None and n.kind == "char" and (n.val.isdigit() or n.val == "."):
                    num += n.val
                    self.pos += 1
                return SymNode(num, style="upright")
            if ch.isalpha():
                return SymNode(ch, style="math")
            if ch == "-":
                return SymNode("−", style="upright")
            return SymNode(ch, style="upright")

        if tok.kind == "cmd":
            self.pos += 1
            cmd = tok.val

            if cmd in _SPACE_EMS:
                return SpaceNode(_SPACE_EMS[cmd])

            if cmd in ("frac", "dfrac", "tfrac", "cfrac"):
                num = self._parse_group_or_atom()
                den = self._parse_group_or_atom()
                return FracNode(num, den, has_bar=True)

            if cmd in ("binom", "dbinom", "tbinom"):
                num = self._parse_group_or_atom()
                den = self._parse_group_or_atom()
                return FracNode(num, den, has_bar=False, left_delim="(", right_delim=")")

            if cmd == "sqrt":
                idx = self._parse_optional_bracket()
                rad = self._parse_group_or_atom()
                return SqrtNode(radicand=rad, index=idx)

            if cmd == "left":
                left_d = self._parse_delim_token()
                inner = self.parse(stop_cmds={"right"})
                right_d = ""
                if self.peek() and self.peek().kind == "cmd" and self.peek().val == "right":
                    self.pos += 1
                    right_d = self._parse_delim_token()
                return DelimNode(left_d, inner, right_d)

            if cmd in _SIZE_COMMANDS:
                d = self._parse_delim_token()
                return SymNode(d, style="upright")

            if cmd in _ACCENT_COMMANDS:
                inner = self._parse_group_or_atom()
                return AccentNode(cmd, inner)

            if cmd in ("overset", "stackrel"):
                above = self._parse_group_or_atom()
                base = self._parse_group_or_atom()
                return StackNode(base=base, above=above)

            if cmd == "underset":
                below = self._parse_group_or_atom()
                base = self._parse_group_or_atom()
                return StackNode(base=base, below=below)

            if cmd == "boxed":
                inner = self._parse_group_or_atom()
                return BoxedNode(inner=inner)

            if cmd in _FONT_COMMANDS:
                style = _FONT_COMMANDS[cmd]
                if style == "text":
                    txt = self._parse_raw_braced_text()
                    return SymNode(txt, style="text")
                if style == "bb":
                    txt = self._parse_raw_braced_text()
                    mapped = "".join(_BLACKBOARD_MAP.get(c, c) for c in txt)
                    return SymNode(mapped, style="upright")
                if style == "cal":
                    txt = self._parse_raw_braced_text()
                    mapped = "".join(_SCRIPT_MAP.get(c, c) for c in txt)
                    return SymNode(mapped, style="upright")
                inner = self._parse_group_or_atom()
                return self._apply_style(inner, style)

            if cmd in ("color", "textcolor"):
                _ = self._parse_raw_braced_text()
                return self._parse_group_or_atom()

            if cmd == "begin":
                env = self._parse_raw_braced_text().strip()
                return self._parse_environment(env)

            if cmd in _FUNCTIONS:
                return SymNode(
                    cmd,
                    style="upright",
                    is_large_op=(cmd in _LIMIT_FUNCS),
                    limits_mode="auto",
                )

            if cmd in _SYMBOLS:
                sym_char = _SYMBOLS[cmd]
                style = "upright" if (cmd in _UPRIGHT_SYMBOLS or not sym_char.isalpha()) else "math"
                return SymNode(
                    sym_char,
                    style=style,
                    is_large_op=(cmd in _LARGE_OPS),
                    limits_mode="auto",
                )

            if cmd in ("displaystyle", "textstyle", "scriptstyle", "nonumber", "notag", "label"):
                return SpaceNode(0.0)

            # Fallback for unknown commands: render text cleanly without backslash
            return SymNode(cmd, style="upright")

        self.pos += 1
        return None

    def _apply_style(self, node: _Node, style: str) -> _Node:
        if isinstance(node, SymNode):
            return SymNode(node.text, style=style, is_large_op=node.is_large_op, limits_mode=node.limits_mode)
        if isinstance(node, SeqNode):
            return SeqNode([self._apply_style(it, style) for it in node.items])
        return node

    def _parse_environment(self, env: str) -> _Node:
        # Skip column spec for array environment: \begin{array}{ccc}
        if env == "array":
            _ = self._parse_raw_braced_text()

        rows: list[list[_Node]] = []
        current_row: list[_Node] = []

        while (tok := self.peek()) is not None:
            if tok.kind == "cmd" and tok.val == "end":
                self.pos += 1
                _ = self._parse_raw_braced_text()
                break
            cell = self.parse(stop_cmds={"end"})
            current_row.append(cell)

            nxt = self.peek()
            if nxt is None:
                break
            if nxt.kind == "amp":
                self.pos += 1
                continue
            if nxt.kind == "nl":
                self.pos += 1
                # Consume optional \\[4pt] spacing argument
                self._parse_optional_bracket()
                rows.append(current_row)
                current_row = []
                continue

        if current_row:
            rows.append(current_row)

        env_delims = {
            "matrix": ("", "", "center"),
            "pmatrix": ("(", ")", "center"),
            "bmatrix": ("[", "]", "center"),
            "Bmatrix": ("{", "}", "center"),
            "vmatrix": ("|", "|", "center"),
            "Vmatrix": ("‖", "‖", "center"),
            "smallmatrix": ("(", ")", "center"),
            "cases": ("{", "", "left"),
            "aligned": ("", "", "aligned"),
            "align": ("", "", "aligned"),
            "align*": ("", "", "aligned"),
            "gathered": ("", "", "center"),
            "gather": ("", "", "center"),
            "gather*": ("", "", "center"),
            "array": ("", "", "center"),
        }
        ld, rd, align = env_delims.get(env, ("", "", "center"))
        return MatrixNode(rows=rows, left_delim=ld, right_delim=rd, align=align)


# ─────────────────────────────────────────────────────────────────────────────
# Box Model & QPainter Renderer
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class _Box:
    width: float
    ascent: float    # distance above baseline
    descent: float   # distance below baseline
    draw: Callable[[QPainter, float, float], None]  # (painter, x, baseline_y)

    @property
    def height(self) -> float:
        return self.ascent + self.descent


class _MathLayout:
    def __init__(self, font_size: float, color: QColor, display: bool):
        self.base_size = font_size
        self.color = color
        self.display = display

    def _font(self, size: float, style: str) -> QFont:
        import sys
        is_mac = sys.platform == "darwin"

        if style == "mono":
            f = QFont("Menlo" if is_mac else "Cascadia Code")
            if not is_mac and f.family() != "Cascadia Code":
                f = QFont("Consolas")
        elif style == "text":
            f = QFont(".AppleSystemUIFont" if is_mac else "Segoe UI Variable")
            if not is_mac and "Segoe" not in f.family():
                f = QFont("Segoe UI")
        elif style == "sans":
            f = QFont(".AppleSystemUIFont" if is_mac else "Segoe UI")
        else:
            if is_mac:
                f = QFont("STIX Two Math")
                if f.family() != "STIX Two Math":
                    f = QFont("Times New Roman")
            else:
                f = QFont("Cambria Math")
                if f.family() != "Cambria Math":
                    f = QFont("Cambria")

        f.setPixelSize(max(9, int(round(size))))
        f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        f.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        if style in ("math", "bold_italic"):
            f.setItalic(True)
        if style in ("bold", "bold_italic"):
            f.setBold(True)
        return f

    def _axis_offset(self, size: float) -> float:
        """Height of math axis (fraction bar / '=' center) above baseline."""
        fm = QFontMetricsF(self._font(size, "upright"))
        return fm.xHeight() * 0.52

    def layout(self, node: _Node, size: float, display: bool) -> _Box:
        if isinstance(node, SpaceNode):
            return _Box(max(0.0, node.em * size), 0.0, 0.0, lambda p, x, y: None)

        if isinstance(node, SymNode):
            return self._layout_sym(node, size, display)

        if isinstance(node, SeqNode):
            return self._layout_seq(node, size, display)

        if isinstance(node, FracNode):
            return self._layout_frac(node, size, display)

        if isinstance(node, SqrtNode):
            return self._layout_sqrt(node, size, display)

        if isinstance(node, ScriptNode):
            return self._layout_script(node, size, display)

        if isinstance(node, DelimNode):
            return self._layout_delim(node, size, display)

        if isinstance(node, AccentNode):
            return self._layout_accent(node, size, display)

        if isinstance(node, MatrixNode):
            return self._layout_matrix(node, size, display)

        if isinstance(node, StackNode):
            return self._layout_stack(node, size, display)

        if isinstance(node, BoxedNode):
            return self._layout_boxed(node, size, display)

        return _Box(0.0, 0.0, 0.0, lambda p, x, y: None)

    def _layout_boxed(self, node: BoxedNode, size: float, display: bool) -> _Box:
        inner = self.layout(node.inner, size, display)
        pad_x = max(5.0, size * 0.35)
        pad_y = max(3.5, size * 0.22)
        stroke = max(0.9, size * 0.055)
        color = self.color
        fill = QColor(color.red(), color.green(), color.blue(), 10)
        border = QColor(color.red(), color.green(), color.blue(), 70)
        total_w = inner.width + pad_x * 2
        ascent = inner.ascent + pad_y
        descent = inner.descent + pad_y

        def _draw(p: QPainter, x: float, y: float):
            rect = QRectF(x + 0.5, y - ascent + 0.5, total_w - 1.0, ascent + descent - 1.0)
            p.setPen(QPen(border, stroke))
            p.setBrush(fill)
            p.drawRoundedRect(rect, 5.0, 5.0)
            inner.draw(p, x + pad_x, y)

        return _Box(total_w, ascent, descent, _draw)

    def _layout_sym(self, node: SymNode, size: float, display: bool) -> _Box:
        txt = node.text
        if not txt:
            return _Box(0.0, 0.0, 0.0, lambda p, x, y: None)

        draw_size = size
        if node.is_large_op and txt in ("∑", "∏", "∐", "∫", "∬", "∭", "∮", "⋃", "⋂", "⨁", "⨂"):
            draw_size = size * (1.42 if display else 1.15)

        font = self._font(draw_size, node.style)
        fm = QFontMetricsF(font)
        rect = fm.tightBoundingRect(txt)
        adv = fm.horizontalAdvance(txt)
        overhang = max(0.0, rect.right() - adv)
        w = adv + (overhang + 0.5 if node.style in ("math", "bold_italic") else overhang * 0.5)
        ascent = max(fm.ascent() * 0.85, -rect.top() + 0.5)
        descent = max(fm.descent() * 0.65, rect.bottom() + 0.5)

        # Center large operators around the math axis
        shift_y = 0.0
        if node.is_large_op and txt in ("∑", "∏", "∐", "∫", "∬", "∭", "∮", "⋃", "⋂", "⨁", "⨂"):
            mid_glyph = (rect.top() + rect.bottom()) / 2.0
            axis = -self._axis_offset(size)
            shift_y = axis - mid_glyph
            ascent = max(ascent - shift_y, -rect.top() - shift_y + 1.0)
            descent = max(descent + shift_y, rect.bottom() + shift_y + 1.0)

        color = self.color

        def _draw(p: QPainter, x: float, y: float, f=font, t=txt, sy=shift_y, c=color):
            p.setFont(f)
            p.setPen(c)
            p.drawText(QPointF(x, y + sy), t)

        return _Box(w, ascent, descent, _draw)

    def _layout_seq(self, node: SeqNode, size: float, display: bool) -> _Box:
        if not node.items:
            return _Box(0.0, 0.0, 0.0, lambda p, x, y: None)

        boxes: list[_Box] = []
        gaps: list[float] = []
        prev_item: Optional[_Node] = None

        def _is_binary_op(idx: int) -> bool:
            nd = node.items[idx]
            if not (isinstance(nd, SymNode) and nd.text in _BINARY_REL_OPS):
                return False
            if nd.text in _UNARY_CANDIDATES:
                if idx == 0:
                    return False
                prev = node.items[idx - 1]
                if isinstance(prev, SymNode) and (prev.text in _BINARY_REL_OPS or prev.text in ("(", "[", "{", ",", ";", ":")):
                    return False
            return True

        for idx, item in enumerate(node.items):
            gap = 0.0
            if prev_item is not None and not isinstance(item, SpaceNode) and not isinstance(prev_item, SpaceNode):
                if _is_binary_op(idx):
                    gap = size * 0.16
                elif _is_binary_op(idx - 1):
                    gap = size * 0.16
                elif isinstance(prev_item, SymNode) and prev_item.text in (",", ";", ":"):
                    gap = size * 0.15
                elif isinstance(prev_item, SymNode) and prev_item.text in _FUNCTIONS:
                    gap = size * 0.12
                elif isinstance(item, SymNode) and item.text in _FUNCTIONS:
                    gap = size * 0.10
            gaps.append(gap)
            boxes.append(self.layout(item, size, display))
            prev_item = item

        x_positions: list[float] = []
        cur_x = 0.0
        for gap, b in zip(gaps, boxes):
            cur_x += gap
            x_positions.append(cur_x)
            cur_x += b.width

        ascent = max((b.ascent for b in boxes), default=0.0)
        descent = max((b.descent for b in boxes), default=0.0)

        def _draw(p: QPainter, x: float, y: float, items=list(zip(x_positions, boxes))):
            for dx, b in items:
                b.draw(p, x + dx, y)

        return _Box(cur_x, ascent, descent, _draw)

    def _layout_frac(self, node: FracNode, size: float, display: bool) -> _Box:
        child_size = max(size * (0.86 if display else 0.78), 10.0)
        num_box = self.layout(node.num, child_size, False)
        den_box = self.layout(node.den, child_size, False)

        axis = self._axis_offset(size)
        pad_x = max(2.0, size * 0.14)
        gap_y = max(2.2, size * 0.15)
        bar_thick = max(1.0, size * 0.065)

        inner_w = max(num_box.width, den_box.width) + pad_x * 2
        ascent = axis + bar_thick * 0.5 + gap_y + num_box.height
        descent = max(0.0, -axis + bar_thick * 0.5 + gap_y + den_box.height)

        color = self.color

        def _draw(p: QPainter, x: float, y: float):
            axis_y = y - axis
            num_base_y = axis_y - bar_thick * 0.5 - gap_y - num_box.descent
            den_base_y = axis_y + bar_thick * 0.5 + gap_y + den_box.ascent

            num_box.draw(p, x + (inner_w - num_box.width) * 0.5, num_base_y)
            den_box.draw(p, x + (inner_w - den_box.width) * 0.5, den_base_y)

            if node.has_bar:
                pen = QPen(color, bar_thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.drawLine(QPointF(x + pad_x * 0.25, axis_y), QPointF(x + inner_w - pad_x * 0.25, axis_y))

        frac_box = _Box(inner_w, ascent, descent, _draw)
        if node.left_delim or node.right_delim:
            return self._wrap_delims(frac_box, node.left_delim, node.right_delim, size)
        return frac_box

    def _layout_sqrt(self, node: SqrtNode, size: float, display: bool) -> _Box:
        rad_box = self.layout(node.radicand, size, display)
        stroke = max(1.1, size * 0.07)
        top_gap = max(2.2, size * 0.16)
        hook_w = max(7.0, size * 0.48)
        pad_r = max(2.0, size * 0.10)

        idx_box: Optional[_Box] = None
        idx_extra_w = 0.0
        if node.index is not None:
            idx_box = self.layout(node.index, max(size * 0.62, 7.5), False)
            idx_extra_w = max(0.0, idx_box.width - hook_w * 0.45)

        ascent = max(rad_box.ascent + top_gap + stroke, size * 0.72)
        descent = max(rad_box.descent + stroke, size * 0.18)
        if idx_box is not None:
            ascent = max(ascent, idx_box.height + size * 0.28)

        total_w = idx_extra_w + hook_w + rad_box.width + pad_r
        color = self.color

        def _draw(p: QPainter, x: float, y: float):
            rx = x + idx_extra_w
            top_y = y - rad_box.ascent - top_gap
            bot_y = y + rad_box.descent * 0.85
            mid_y = (top_y + bot_y) * 0.52

            path = QPainterPath()
            path.moveTo(rx + hook_w * 0.05, mid_y + size * 0.05)
            path.lineTo(rx + hook_w * 0.28, mid_y)
            path.lineTo(rx + hook_w * 0.52, bot_y)
            path.lineTo(rx + hook_w * 0.92, top_y)
            path.lineTo(rx + hook_w + rad_box.width + pad_r * 0.6, top_y)

            pen = QPen(color, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)

            if idx_box is not None:
                ix = x + idx_extra_w + hook_w * 0.40 - idx_box.width
                iy = mid_y - idx_box.descent - size * 0.06
                idx_box.draw(p, max(x, ix), iy)

            rad_box.draw(p, rx + hook_w, y)

        return _Box(total_w, ascent, descent, _draw)

    def _layout_script(self, node: ScriptNode, size: float, display: bool) -> _Box:
        base_box = self.layout(node.base, size, display)
        script_size = max(size * 0.74, 10.0)
        sub_box = self.layout(node.sub, script_size, False) if node.sub is not None else None
        sup_box = self.layout(node.sup, script_size, False) if node.sup is not None else None

        # Check if limits go above/below (e.g. \sum, \prod, \lim in display mode)
        is_above_below = False
        if isinstance(node.base, SymNode) and node.base.is_large_op:
            if node.base.limits_mode == "above_below":
                is_above_below = True
            elif node.base.limits_mode == "auto" and display and not node.base.text.startswith("∫"):
                is_above_below = True

        if is_above_below:
            gap = max(1.5, size * 0.10)
            w = max(
                base_box.width,
                sup_box.width if sup_box else 0.0,
                sub_box.width if sub_box else 0.0,
            )
            ascent = base_box.ascent + (gap + sup_box.height if sup_box else 0.0)
            descent = base_box.descent + (gap + sub_box.height if sub_box else 0.0)

            def _draw(p: QPainter, x: float, y: float):
                base_box.draw(p, x + (w - base_box.width) * 0.5, y)
                if sup_box is not None:
                    sup_y = y - base_box.ascent - gap - sup_box.descent
                    sup_box.draw(p, x + (w - sup_box.width) * 0.5, sup_y)
                if sub_box is not None:
                    sub_y = y + base_box.descent + gap + sub_box.ascent
                    sub_box.draw(p, x + (w - sub_box.width) * 0.5, sub_y)

            return _Box(w, ascent, descent, _draw)

        # Standard right-side sub/superscripts
        sup_shift = max(base_box.ascent * 0.45, size * 0.34)
        sub_shift = max(base_box.descent * 0.55, size * 0.24)

        # Avoid overlap between sup and sub when both are present
        if sup_box is not None and sub_box is not None:
            sup_bottom = -sup_shift + sup_box.descent
            sub_top = sub_shift - sub_box.ascent
            min_gap = size * 0.12
            if sup_bottom + min_gap > sub_top:
                push = (sup_bottom + min_gap - sub_top) * 0.5
                sup_shift += push
                sub_shift += push

        ascent = max(base_box.ascent, (sup_shift + sup_box.ascent) if sup_box else 0.0)
        descent = max(base_box.descent, (sub_shift + sub_box.descent) if sub_box else 0.0)
        script_x = base_box.width + size * 0.03
        extra_w = max(sup_box.width if sup_box else 0.0, sub_box.width if sub_box else 0.0)
        total_w = script_x + extra_w

        def _draw(p: QPainter, x: float, y: float):
            base_box.draw(p, x, y)
            if sup_box is not None:
                sup_box.draw(p, x + script_x, y - sup_shift)
            if sub_box is not None:
                sub_box.draw(p, x + script_x, y + sub_shift)

        return _Box(total_w, ascent, descent, _draw)

    def _layout_delim(self, node: DelimNode, size: float, display: bool) -> _Box:
        inner_box = self.layout(node.inner, size, display)
        return self._wrap_delims(inner_box, node.left, node.right, size)

    def _wrap_delims(self, inner: _Box, left: str, right: str, size: float) -> _Box:
        pad = max(1.5, size * 0.10)
        ascent = max(inner.ascent + pad, size * 0.72)
        descent = max(inner.descent + pad, size * 0.24)
        total_h = ascent + descent

        # Use font glyph when single-line tall; draw crisp vector brackets when taller
        use_vector = total_h > size * 1.45

        def _delim_width(d: str) -> float:
            if not d:
                return 0.0
            if not use_vector:
                fm = QFontMetricsF(self._font(size, "upright"))
                return fm.horizontalAdvance(d) + size * 0.06
            if d in ("|",):
                return max(5.0, size * 0.30)
            if d in ("‖",):
                return max(8.0, size * 0.45)
            return max(7.0, min(14.0, size * 0.42 + total_h * 0.07))

        lw = _delim_width(left)
        rw = _delim_width(right)
        gap = size * 0.06 if (lw or rw) else 0.0
        total_w = lw + (gap if lw else 0.0) + inner.width + (gap if rw else 0.0) + rw
        color = self.color

        def _draw(p: QPainter, x: float, y: float):
            top = y - ascent
            bot = y + descent
            if left:
                self._draw_delim(p, left, x, top, bot, lw, y, size, use_vector, color)
            ix = x + lw + (gap if lw else 0.0)
            inner.draw(p, ix, y)
            if right:
                rx = ix + inner.width + gap
                self._draw_delim(p, right, rx, top, bot, rw, y, size, use_vector, color)

        return _Box(total_w, ascent, descent, _draw)

    def _draw_delim(
        self,
        p: QPainter,
        d: str,
        x: float,
        top: float,
        bot: float,
        w: float,
        baseline_y: float,
        size: float,
        use_vector: bool,
        color: QColor,
    ) -> None:
        if not use_vector:
            p.setFont(self._font(size, "upright"))
            p.setPen(color)
            p.drawText(QPointF(x, baseline_y), d)
            return

        stroke = max(1.15, size * 0.07)
        pen = QPen(color, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)

        h = bot - top
        mid_y = (top + bot) * 0.5
        pad_x = w * 0.20

        path = QPainterPath()
        if d == "(":
            x_out = x + w * 0.25
            x_edge = x + w * 0.85
            path.moveTo(x_edge, top)
            path.cubicTo(x_out, top + h * 0.22, x_out, bot - h * 0.22, x_edge, bot)
        elif d == ")":
            x_out = x + w * 0.75
            x_edge = x + w * 0.15
            path.moveTo(x_edge, top)
            path.cubicTo(x_out, top + h * 0.22, x_out, bot - h * 0.22, x_edge, bot)
        elif d == "[":
            x_bar = x + w * 0.30
            x_tip = x + w * 0.85
            path.moveTo(x_tip, top)
            path.lineTo(x_bar, top)
            path.lineTo(x_bar, bot)
            path.lineTo(x_tip, bot)
        elif d == "]":
            x_bar = x + w * 0.70
            x_tip = x + w * 0.15
            path.moveTo(x_tip, top)
            path.lineTo(x_bar, top)
            path.lineTo(x_bar, bot)
            path.lineTo(x_tip, bot)
        elif d == "{":
            x_mid = x + w * 0.52
            x_tip = x + w * 0.16
            x_end = x + w * 0.88
            path.moveTo(x_end, top)
            path.cubicTo(x_mid, top, x_mid, mid_y - h * 0.06, x_tip, mid_y)
            path.cubicTo(x_mid, mid_y + h * 0.06, x_mid, bot, x_end, bot)
        elif d == "}":
            x_mid = x + w * 0.48
            x_tip = x + w * 0.84
            x_end = x + w * 0.12
            path.moveTo(x_end, top)
            path.cubicTo(x_mid, top, x_mid, mid_y - h * 0.06, x_tip, mid_y)
            path.cubicTo(x_mid, mid_y + h * 0.06, x_mid, bot, x_end, bot)
        elif d == "|":
            cx = x + w * 0.5
            path.moveTo(cx, top)
            path.lineTo(cx, bot)
        elif d == "‖":
            x1 = x + w * 0.34
            x2 = x + w * 0.66
            path.moveTo(x1, top)
            path.lineTo(x1, bot)
            path.moveTo(x2, top)
            path.lineTo(x2, bot)
        elif d == "⟨":
            path.moveTo(x + w - pad_x, top)
            path.lineTo(x + pad_x, mid_y)
            path.lineTo(x + w - pad_x, bot)
        elif d == "⟩":
            path.moveTo(x + pad_x, top)
            path.lineTo(x + w - pad_x, mid_y)
            path.lineTo(x + pad_x, bot)
        elif d == "⌊":
            x_bar = x + w * 0.30
            path.moveTo(x_bar, top)
            path.lineTo(x_bar, bot)
            path.lineTo(x + w * 0.85, bot)
        elif d == "⌋":
            x_bar = x + w * 0.70
            path.moveTo(x_bar, top)
            path.lineTo(x_bar, bot)
            path.lineTo(x + w * 0.15, bot)
        elif d == "⌈":
            x_bar = x + w * 0.30
            path.moveTo(x + w * 0.85, top)
            path.lineTo(x_bar, top)
            path.lineTo(x_bar, bot)
        elif d == "⌉":
            x_bar = x + w * 0.70
            path.moveTo(x + w * 0.15, top)
            path.lineTo(x_bar, top)
            path.lineTo(x_bar, bot)
        else:
            p.setFont(self._font(size, "upright"))
            p.setPen(color)
            p.drawText(QPointF(x, baseline_y), d)
            return

        p.drawPath(path)

    def _layout_accent(self, node: AccentNode, size: float, display: bool) -> _Box:
        inner = self.layout(node.inner, size, display)
        stroke = max(1.0, size * 0.065)
        gap = max(1.8, size * 0.12)
        acc_h = max(3.5, size * 0.22)
        color = self.color

        if node.kind == "underline":
            ascent = inner.ascent
            descent = inner.descent + gap + stroke

            def _draw(p: QPainter, x: float, y: float):
                inner.draw(p, x, y)
                ly = y + inner.descent + gap * 0.6
                p.setPen(QPen(color, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(x, ly), QPointF(x + inner.width, ly))

            return _Box(inner.width, ascent, descent, _draw)

        ascent = inner.ascent + gap + acc_h
        descent = inner.descent

        def _draw(p: QPainter, x: float, y: float):
            inner.draw(p, x, y)
            ay = y - inner.ascent - gap
            w = max(inner.width, size * 0.36)
            sx = x + (inner.width - w) * 0.5
            ex = sx + w
            cx = (sx + ex) * 0.5
            pen = QPen(color, stroke, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)

            if node.kind in ("bar", "overline"):
                p.drawLine(QPointF(sx, ay - acc_h * 0.3), QPointF(ex, ay - acc_h * 0.3))
            elif node.kind in ("hat", "widehat"):
                path = QPainterPath()
                path.moveTo(sx + w * 0.1, ay)
                path.lineTo(cx, ay - acc_h * 0.85)
                path.lineTo(ex - w * 0.1, ay)
                p.drawPath(path)
            elif node.kind in ("tilde", "widetilde"):
                path = QPainterPath()
                path.moveTo(sx + w * 0.08, ay - acc_h * 0.2)
                path.cubicTo(
                    sx + w * 0.35, ay - acc_h * 0.9,
                    sx + w * 0.65, ay + acc_h * 0.3,
                    ex - w * 0.08, ay - acc_h * 0.4,
                )
                p.drawPath(path)
            elif node.kind == "vec":
                ly = ay - acc_h * 0.35
                p.drawLine(QPointF(sx, ly), QPointF(ex, ly))
                p.drawLine(QPointF(ex - acc_h * 0.55, ly - acc_h * 0.45), QPointF(ex, ly))
                p.drawLine(QPointF(ex - acc_h * 0.55, ly + acc_h * 0.45), QPointF(ex, ly))
            elif node.kind == "dot":
                p.setBrush(color)
                p.drawEllipse(QPointF(cx, ay - acc_h * 0.35), stroke * 0.75, stroke * 0.75)
            elif node.kind == "ddot":
                p.setBrush(color)
                d_off = max(2.0, w * 0.18)
                p.drawEllipse(QPointF(cx - d_off, ay - acc_h * 0.35), stroke * 0.7, stroke * 0.7)
                p.drawEllipse(QPointF(cx + d_off, ay - acc_h * 0.35), stroke * 0.7, stroke * 0.7)

        return _Box(inner.width, ascent, descent, _draw)

    def _layout_stack(self, node: StackNode, size: float, display: bool) -> _Box:
        base_box = self.layout(node.base, size, display)
        sub_size = max(size * 0.68, 7.5)
        abv_box = self.layout(node.above, sub_size, False) if node.above else None
        bel_box = self.layout(node.below, sub_size, False) if node.below else None

        gap = max(1.5, size * 0.10)
        w = max(base_box.width, abv_box.width if abv_box else 0.0, bel_box.width if bel_box else 0.0)
        ascent = base_box.ascent + (gap + abv_box.height if abv_box else 0.0)
        descent = base_box.descent + (gap + bel_box.height if bel_box else 0.0)

        def _draw(p: QPainter, x: float, y: float):
            base_box.draw(p, x + (w - base_box.width) * 0.5, y)
            if abv_box:
                abv_box.draw(p, x + (w - abv_box.width) * 0.5, y - base_box.ascent - gap - abv_box.descent)
            if bel_box:
                bel_box.draw(p, x + (w - bel_box.width) * 0.5, y + base_box.descent + gap + bel_box.ascent)

        return _Box(w, ascent, descent, _draw)

    def _layout_matrix(self, node: MatrixNode, size: float, display: bool) -> _Box:
        if not node.rows:
            return _Box(0.0, 0.0, 0.0, lambda p, x, y: None)

        num_cols = max(len(r) for r in node.rows)
        cell_boxes: list[list[_Box]] = []
        col_widths = [0.0] * num_cols
        row_ascents: list[float] = []
        row_descents: list[float] = []

        for r in node.rows:
            row_b: list[_Box] = []
            max_a = size * 0.55
            max_d = size * 0.22
            for c_idx in range(num_cols):
                if c_idx < len(r):
                    b = self.layout(r[c_idx], size, display)
                else:
                    b = _Box(0.0, 0.0, 0.0, lambda p, x, y: None)
                row_b.append(b)
                col_widths[c_idx] = max(col_widths[c_idx], b.width)
                max_a = max(max_a, b.ascent)
                max_d = max(max_d, b.descent)
            cell_boxes.append(row_b)
            row_ascents.append(max_a)
            row_descents.append(max_d)

        col_gap = size * (0.35 if node.align == "aligned" else 0.65)
        row_gap = size * 0.35
        total_w = sum(col_widths) + col_gap * max(0, num_cols - 1)
        total_h = sum(a + d for a, d in zip(row_ascents, row_descents)) + row_gap * max(0, len(node.rows) - 1)

        axis = self._axis_offset(size)
        ascent = total_h * 0.5 + axis
        descent = total_h * 0.5 - axis

        def _draw(p: QPainter, x: float, y: float):
            cur_y = y - ascent
            for r_idx, row_b in enumerate(cell_boxes):
                base_y = cur_y + row_ascents[r_idx]
                cur_x = x
                for c_idx, b in enumerate(row_b):
                    cw = col_widths[c_idx]
                    if node.align == "left":
                        dx = 0.0
                    elif node.align == "aligned":
                        dx = (cw - b.width) if (c_idx % 2 == 0) else 0.0
                    else:
                        dx = (cw - b.width) * 0.5
                    b.draw(p, cur_x + dx, base_y)
                    cur_x += cw + col_gap
                cur_y += row_ascents[r_idx] + row_descents[r_idx] + row_gap

        grid_box = _Box(total_w, ascent, descent, _draw)
        if node.left_delim or node.right_delim:
            return self._wrap_delims(grid_box, node.left_delim, node.right_delim, size)
        return grid_box


# ─────────────────────────────────────────────────────────────────────────────
# Rendering cache & public API
# ─────────────────────────────────────────────────────────────────────────────

_RENDER_CACHE: dict[tuple[str, bool, bool, float], tuple[str, int, int]] = {}
_MAX_CACHE_SIZE = 512


def render_latex_to_png_b64(
    latex: str,
    display: bool = False,
    dark_mode: bool = True,
    ui_scale: float = 1.0,
) -> tuple[str, int, int]:
    """
    Render a LaTeX math expression to a base64-encoded PNG image.
    Returns (base64_str, logical_width, logical_height).
    """
    scale_key = round(float(ui_scale), 2)
    cache_key = (latex, display, dark_mode, scale_key)
    if cache_key in _RENDER_CACHE:
        return _RENDER_CACHE[cache_key]

    tokens = _tokenize(latex.strip())
    ast = _Parser(tokens).parse()
    if display and isinstance(ast, BoxedNode):
        ast = ast.inner

    font_size = (16.5 if display else 14.8) * scale_key
    color = QColor(242, 245, 250, 245) if dark_mode else QColor(22, 24, 28, 240)

    layout_engine = _MathLayout(font_size, color, display)
    box = layout_engine.layout(ast, font_size, display)
    axis = layout_engine._axis_offset(font_size)

    pad_x = 20.0 if display else 2.5
    pad_y = 12.0 if display else 2.0

    if display:
        logical_w = max(48, int(math.ceil(box.width + pad_x * 2)))
        logical_h = max(28, int(math.ceil(box.height + pad_y * 2)))
        content_x = (logical_w - box.width) * 0.5
        baseline_y = pad_y + box.ascent
    else:
        # Center the formula's math axis vertically so HTML `vertical-align: middle`
        # aligns the formula baseline cleanly with surrounding body text.
        min_half = font_size * 0.56
        above_axis = max(box.ascent - axis, min_half)
        below_axis = max(box.descent + axis, min_half)
        half_h = max(above_axis, below_axis) + pad_y
        logical_w = max(6, int(math.ceil(box.width + pad_x * 2)))
        logical_h = max(14, int(math.ceil(half_h * 2.0)))
        content_x = pad_x
        baseline_y = half_h + axis

    scale = 4.0  # 4x supersampling for crisp HiDPI Windows rendering
    img = QImage(
        int(math.ceil(logical_w * scale)),
        int(math.ceil(logical_h * scale)),
        QImage.Format.Format_ARGB32_Premultiplied,
    )
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.scale(scale, scale)

    if display:
        frame_bg = QColor(255, 255, 255, 11) if dark_mode else QColor(0, 0, 0, 10)
        frame_bd = QColor(255, 255, 255, 28) if dark_mode else QColor(0, 0, 0, 28)
        frame_rect = QRectF(0.6, 0.6, logical_w - 1.2, logical_h - 1.2)
        painter.setPen(QPen(frame_bd, 0.9))
        painter.setBrush(frame_bg)
        painter.drawRoundedRect(frame_rect, 10.0, 10.0)

    box.draw(painter, content_x, baseline_y)
    painter.end()

    qbuf = QBuffer()
    qbuf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(qbuf, "PNG")
    b64 = base64.b64encode(bytes(qbuf.data())).decode("ascii")

    if len(_RENDER_CACHE) >= _MAX_CACHE_SIZE:
        _RENDER_CACHE.clear()
    _RENDER_CACHE[cache_key] = (b64, logical_w, logical_h)
    return b64, logical_w, logical_h


# ─────────────────────────────────────────────────────────────────────────────
# Markdown + Math extraction & HTML assembly
# ─────────────────────────────────────────────────────────────────────────────

_CODE_FENCE_RE = re.compile(
    r"(^|\n)([ \t]{0,3})(```+|~~~+)([^\n]*)\n(.*?)\n\2\3[ \t]*(?=\n|$)",
    re.DOTALL,
)
_INLINE_CODE_RE = re.compile(r"(`+)([^`\n]+?)\1")
_DOLLAR_BLOCK_RE = re.compile(r"\$\$(.+?)\$\$", re.DOTALL)
_BRACKET_BLOCK_RE = re.compile(r"\\\[(.+?)\\\]", re.DOTALL)
_STANDLONE_BRACKET_BLOCK_RE = re.compile(
    r"(?:^|\n)[ \t]*\[[ \t]*\n(.*?)\n[ \t]*\][ \t]*(?=\n|$)",
    re.DOTALL,
)
_PAREN_INLINE_RE = re.compile(r"\\\((.+?)\\\)", re.DOTALL)
_DOLLAR_INLINE_RE = re.compile(r"(?<!\\)(?<!\$)\$(?!\$)([^\n$]+?)(?<!\\)\$(?!\$)")

_LATEX_INDICATOR_RE = re.compile(
    r"\\(?:frac|dfrac|tfrac|nabla|partial|sum|int|iint|prod|sqrt|begin|left|right|"
    r"theta|alpha|beta|gamma|delta|Delta|Sigma|lambda|sigma|mu|phi|psi|omega|"
    r"cdot|times|approx|equiv|leq|geq|neq|in|forall|exists|to|rightarrow|Rightarrow|"
    r"hat|bar|vec|tilde|mathbb|mathcal|mathbf|text|mathrm|dots|cdots|ldots)\b"
)
_CODE_DISQUALIFIER_RE = re.compile(
    r"(?:^\s*(?:def|class|import|from|function|const|let|var|return|#include|SELECT|CREATE|pip|npm|git)\b|"
    r"://|console\.|print\(|;\s*$)",
    re.MULTILINE,
)


def _looks_like_latex_math(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return False
    if _CODE_DISQUALIFIER_RE.search(stripped):
        return False
    return bool(_LATEX_INDICATOR_RE.search(stripped))


def _strip_outer_math_delimiters(expr: str) -> str:
    s = expr.strip()
    for left, right in (("$$", "$$"), ("\\[", "\\]"), ("\\(", "\\)"), ("$", "$")):
        if s.startswith(left) and s.endswith(right) and len(s) > len(left) + len(right):
            return s[len(left) : -len(right)].strip()
    return s


def _split_math_block(expr: str) -> list[str]:
    """Split multi-equation fenced math blocks separated by blank lines (outside \\begin...\\end)."""
    s = _strip_outer_math_delimiters(expr)
    if "\\begin{" in s or "\n\n" not in s:
        return [s] if s else []
    parts = [p.strip() for p in re.split(r"\n\s*\n", s) if p.strip()]
    return parts or ([s] if s else [])


def _is_valid_inline_dollar_math(inner: str) -> bool:
    if not inner or not inner.strip():
        return False
    # Reject obvious currency spans like "$50 and $100" or "$ 50"
    if inner[0].isspace() and inner[-1].isspace() and not _LATEX_INDICATOR_RE.search(inner) and "=" not in inner:
        return False
    if re.match(r"^\d[\d,.]*\s+[A-Za-z]{2,}", inner.strip()):
        if not _LATEX_INDICATOR_RE.search(inner) and not any(op in inner for op in "^_=+*/<>"):
            return False
    return True


def _build_math_html(
    expr: str,
    display: bool,
    dark_mode: bool,
    ui_scale: float = 1.0,
    window_width: int = 600,
) -> str:
    try:
        b64, logical_w, logical_h = render_latex_to_png_b64(
            expr, display=display, dark_mode=dark_mode, ui_scale=ui_scale
        )
        max_w = max(320, window_width - (85 if display else 135))
        if logical_w > max_w:
            scale = max_w / float(logical_w)
            logical_w = max(1, int(round(logical_w * scale)))
            logical_h = max(1, int(round(logical_h * scale)))

        img_tag = (
            f'<img src="data:image/png;base64,{b64}" '
            f'width="{logical_w}" height="{logical_h}" '
            f'style="vertical-align: middle;">'
        )
        if display:
            return f'<div style="text-align: center; margin: 10px 0;">{img_tag}</div>'
        return img_tag
    except Exception as exc:
        log.warning("Math render failed for %r: %s", expr, exc)
        escaped = (
            expr.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        return f"<code>{escaped}</code>"


_CODE_SNIPPETS: dict[str, str] = {}
_MAX_CODE_SNIPPETS = 512


def get_code_snippet(code_id: str) -> str:
    """Return the raw code text registered for a code_id."""
    return _CODE_SNIPPETS.get(code_id, "")


def _highlight_code_to_html(code: str, lang: str, dark_mode: bool) -> str:
    """Syntax-highlight a fenced code block into a rounded-frame table for _ChatTextBrowser."""
    import hashlib

    clean_code = code.rstrip("\r\n")
    code_id = hashlib.sha1(clean_code.encode("utf-8")).hexdigest()[:12]
    if len(_CODE_SNIPPETS) >= _MAX_CODE_SNIPPETS:
        _CODE_SNIPPETS.clear()
    _CODE_SNIPPETS[code_id] = clean_code

    escaped_fallback = (
        clean_code.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    highlighted = escaped_fallback
    try:
        from pygments import highlight
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import TextLexer, get_lexer_by_name, guess_lexer

        lexer = None
        if lang:
            try:
                lexer = get_lexer_by_name(lang, stripall=False)
            except Exception:
                lexer = None
        if lexer is None:
            if not lang and len(clean_code.strip()) >= 12:
                try:
                    lexer = guess_lexer(clean_code)
                except Exception:
                    lexer = TextLexer()
            else:
                lexer = TextLexer()

        style_name = "one-dark" if dark_mode else "friendly"
        formatter = HtmlFormatter(nowrap=True, noclasses=True, style=style_name)
        highlighted = highlight(clean_code, lexer, formatter).rstrip("\r\n")
    except Exception as exc:
        log.debug("Pygments highlight fallback for lang=%r: %s", lang, exc)

    base_fg = "#E6EDF3" if dark_mode else "#1F2328"
    lang_fg = "rgba(255,255,255,0.45)" if dark_mode else "rgba(0,0,0,0.45)"
    header_label = (
        lang.strip()
        .upper()
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        if lang.strip()
        else "CODE"
    )
    header_html = (
        f'<div style="font-family: \'Segoe UI Variable\', \'Segoe UI\', sans-serif; '
        f'font-size: 10px; font-weight: 600; color: {lang_fg}; '
        f'margin: 0 0 8px 0; padding-right: 64px; letter-spacing: 0.6px;">'
        f'<a name="scode_{code_id}"></a>{header_label}</div>'
    )

    # Invisible (1,2,3,0) border marks this QTextTable for rounded painting in _ChatTextBrowser.
    # Explicit inline padding & border:none on <td> prevents global table CSS from overriding it.
    return (
        '<table class="code-card" width="100%" cellspacing="0" cellpadding="14" '
        'style="border: 1px solid rgba(1,2,3,0); margin-top: 10px; margin-bottom: 14px;">'
        '<tr><td class="code-cell" style="border: none; border-bottom: none;">'
        f"{header_html}"
        f'<pre style="margin: 0; padding: 0; background: transparent; border: none; '
        f"font-family: 'Cascadia Code', 'Consolas', monospace; font-size: 12px; "
        f'line-height: 1.5; color: {base_fg}; white-space: pre-wrap;">{highlighted}</pre>'
        "</td></tr></table>"
    )


def render_markdown_with_math(text: str, dark_mode: bool = True) -> str:
    """
    Convert Markdown + LaTeX math into HTML suitable for QTextBrowser.
    Protects code blocks and extracts math spans BEFORE calling markdown.markdown().
    """
    import markdown

    if not text:
        return ""

    placeholders: dict[str, tuple[str, bool, str]] = {}
    counter = 0

    def _next_token(prefix: str) -> str:
        nonlocal counter
        tok = f"SCENOXIS{prefix}{counter}XEND"
        counter += 1
        return tok

    # 1. Process fenced code blocks first
    def _handle_fence(m: re.Match) -> str:
        leading, indent, fence, lang, body = m.groups()
        lang_clean = lang.strip().lower()
        if lang_clean in ("math", "latex", "tex") or (lang_clean == "" and _looks_like_latex_math(body)):
            blocks = _split_math_block(body)
            tokens = []
            for blk in blocks:
                tok = _next_token("MATHBLK")
                placeholders[tok] = ("math", True, blk)
                tokens.append(tok)
            return leading + "\n\n".join(tokens)
        tok = _next_token("CODEBLK")
        placeholders[tok] = ("code_block", False, (lang.strip(), body))
        return leading + f"\n\n{tok}\n\n"

    work = _CODE_FENCE_RE.sub(_handle_fence, text)

    # 2. Process inline code spans (convert math-inside-backticks, protect real code)
    def _handle_inline_code(m: re.Match) -> str:
        inner = m.group(2)
        stripped = _strip_outer_math_delimiters(inner)
        if _looks_like_latex_math(stripped) and ":\\" not in inner:
            tok = _next_token("MATHINL")
            placeholders[tok] = ("math", False, stripped)
            return tok
        tok = _next_token("CODE")
        placeholders[tok] = ("raw", False, m.group(0))
        return tok

    work = _INLINE_CODE_RE.sub(_handle_inline_code, work)

    # 3. Extract display math: $$...$$ and \[...\]
    def _store_block_math(m: re.Match) -> str:
        expr = m.group(1).strip()
        if not expr:
            return m.group(0)
        tok = _next_token("MATHBLK")
        placeholders[tok] = ("math", True, expr)
        return f"\n\n{tok}\n\n"

    work = _DOLLAR_BLOCK_RE.sub(_store_block_math, work)
    work = _BRACKET_BLOCK_RE.sub(_store_block_math, work)

    def _store_bare_bracket_math(m: re.Match) -> str:
        expr = m.group(1).strip()
        if _looks_like_latex_math(expr):
            tok = _next_token("MATHBLK")
            placeholders[tok] = ("math", True, expr)
            return f"\n\n{tok}\n\n"
        return m.group(0)

    work = _STANDLONE_BRACKET_BLOCK_RE.sub(_store_bare_bracket_math, work)

    # 4. Extract inline math: \(...\) and $...$
    def _store_paren_inline(m: re.Match) -> str:
        expr = m.group(1).strip()
        if not expr:
            return m.group(0)
        tok = _next_token("MATHINL")
        placeholders[tok] = ("math", False, expr)
        return tok

    work = _PAREN_INLINE_RE.sub(_store_paren_inline, work)

    def _store_dollar_inline(m: re.Match) -> str:
        expr = m.group(1)
        if not _is_valid_inline_dollar_math(expr):
            return m.group(0)
        tok = _next_token("MATHINL")
        placeholders[tok] = ("math", False, expr.strip())
        return tok

    work = _DOLLAR_INLINE_RE.sub(_store_dollar_inline, work)

    # 5. Restore raw code placeholders BEFORE markdown runs so markdown formats
    #    fenced/inline code normally, while math placeholders stay protected.
    for tok, (kind, _, payload) in list(placeholders.items()):
        if kind == "raw":
            work = work.replace(tok, payload)

    html = markdown.markdown(
        work,
        extensions=["fenced_code", "tables", "nl2br"],
    )

    try:
        from core.config import get_ui_scale, get_window_width
        ui_scale = get_ui_scale()
        win_w = get_window_width()
    except Exception:
        ui_scale = 1.0
        win_w = 600

    # 6. Replace math and syntax-highlighted code block placeholders
    for tok, (kind, is_display, payload) in placeholders.items():
        if kind == "math":
            rendered = _build_math_html(
                payload, display=is_display, dark_mode=dark_mode, ui_scale=ui_scale, window_width=win_w
            )
            if is_display:
                html = re.sub(rf"<p>\s*{re.escape(tok)}\s*</p>", rendered, html)
            html = html.replace(tok, rendered)
        elif kind == "code_block":
            lang_name, code_body = payload
            rendered = _highlight_code_to_html(code_body, lang_name, dark_mode=dark_mode)
            html = re.sub(rf"<p>\s*{re.escape(tok)}\s*</p>", rendered, html)
            html = html.replace(tok, rendered)

    return html
