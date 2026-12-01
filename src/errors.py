# ── errors.py ────────────────────────────────────────────────────────────────
# Módulo 4.4 — Manejo y reporte de errores léxicos de Cotiza.
#
# Un error léxico NUNCA detiene el análisis: el lexer lo registra, consume el
# lexema defectuoso completo y continúa. Este módulo contiene:
#   · LexError ............ el error con línea, columna y descripción
#   · build_* / classify_*  los constructores de mensajes (una sola fuente de
#                           verdad para el texto que ve el usuario)
#   · format_report ....... impresión de la lista de errores

import re
import unicodedata
from dataclasses import dataclass
from enum import Enum, auto


class ErrorKind(Enum):
    UNKNOWN_SYMBOL       = auto()   # $  @  #  ~  .  &  |  ...
    INVALID_IDENTIFIER   = auto()   # 123abc   @var   a@b   canción
    MALFORMED_NUMBER     = auto()   # 3.   .5   1.2.3   3.14abc
    UNTERMINATED_STRING  = auto()   # "hola   (sin comilla de cierre)
    UNTERMINATED_COMMENT = auto()   # /* nunca se cierra
    INVALID_ESCAPE       = auto()   # "a\q"


@dataclass(frozen=True)
class LexError:
    """Error léxico con ubicación exacta."""

    line:    int
    column:  int
    kind:    ErrorKind
    message: str

    def __str__(self) -> str:
        # Formato pedido por la especificación.
        return f"Line {self.line}, Column {self.column}: {self.message}"


# ── Utilidades ───────────────────────────────────────────────────────────────

def describe_char(ch: str) -> str:
    """Representación legible de un carácter para los mensajes de error.

    Los imprimibles se muestran entre comillas ('$'). Los no imprimibles
    (p. ej. espacio de no separación) se muestran como U+00A0 (NOMBRE).
    """
    if ch.isprintable():
        return f"'{ch}'"
    name = unicodedata.name(ch, "")
    suffix = f" ({name})" if name else ""
    return f"U+{ord(ch):04X}{suffix}"


def _quote_list(chars: list[str]) -> str:
    return ", ".join(describe_char(c) for c in chars)


def _illegal_chars(lexeme: str) -> list[str]:
    """Caracteres del lexema que no son letra ASCII, dígito ni '_' (sin repetir)."""
    seen: list[str] = []
    for ch in lexeme:
        if not re.fullmatch(r"[A-Za-z0-9_]", ch) and ch not in seen:
            seen.append(ch)
    return seen


# ── Constructores de mensajes ────────────────────────────────────────────────

def unknown_symbol(ch: str) -> tuple[ErrorKind, str]:
    msg = f"Unknown symbol {describe_char(ch)} detected."
    # Pistas para los errores más comunes de quien viene de otros lenguajes.
    if ch == "&":
        msg += " Did you mean '&&'?"
    elif ch == "|":
        msg += " Did you mean '||'?"
    elif ch == "." :
        msg += " Cotiza has no member access; decimals need digits on both sides (e.g. 0.5)."
    return ErrorKind.UNKNOWN_SYMBOL, msg


def classify_invalid_word(lexeme: str) -> tuple[ErrorKind, str]:
    """Explica por qué `lexeme` (una 'palabra' mal formada) no es un identificador."""
    illegal = _illegal_chars(lexeme)
    starts_with_digit = lexeme[0] in "0123456789"

    if starts_with_digit and not illegal:
        return (ErrorKind.INVALID_IDENTIFIER,
                f"Invalid identifier '{lexeme}': an identifier cannot start with a digit.")

    if starts_with_digit:
        return (ErrorKind.INVALID_IDENTIFIER,
                f"Invalid identifier '{lexeme}': an identifier cannot start with a digit "
                f"and cannot contain {_quote_list(illegal)}.")

    plural = "characters" if len(illegal) > 1 else "character"
    msg = (f"Invalid identifier '{lexeme}': illegal {plural} {_quote_list(illegal)} "
           f"(only ASCII letters, digits and '_' are allowed, and it must not start with a digit).")
    return ErrorKind.INVALID_IDENTIFIER, msg


def classify_malformed_number(lexeme: str) -> tuple[ErrorKind, str]:
    """Explica por qué `lexeme` no es un NUMBER_INT / NUMBER_FLOAT válido."""
    if re.fullmatch(r"[0-9]+\.[0-9]+[A-Za-z_][A-Za-z0-9_]*", lexeme):
        why = "a number cannot be immediately followed by letters"
    elif lexeme.startswith("."):
        why = "a decimal number needs at least one digit before the '.'"
    elif lexeme.endswith(".") and lexeme.count(".") == 1:
        why = "a decimal number needs at least one digit after the '.'"
    else:
        why = "a number may contain at most one '.' with digits on both sides"
    return ErrorKind.MALFORMED_NUMBER, f"Malformed number '{lexeme}': {why}."


def unterminated_string() -> tuple[ErrorKind, str]:
    return (ErrorKind.UNTERMINATED_STRING,
            "Unterminated string: missing closing '\"' before the end of the line.")


def unterminated_comment() -> tuple[ErrorKind, str]:
    return (ErrorKind.UNTERMINATED_COMMENT,
            "Unterminated block comment: '/*' is never closed with '*/'.")


def invalid_escape(seq: str) -> tuple[ErrorKind, str]:
    return (ErrorKind.INVALID_ESCAPE,
            f"Invalid escape sequence '{seq}' in string "
            f"(valid ones: \\n, \\t, \\r, \\\", \\\\).")


# ── Reporte ──────────────────────────────────────────────────────────────────

def _context(source_lines: list[str], err: LexError) -> list[str]:
    """Línea de código fuente + marcador '^' bajo la columna del error."""
    if not 1 <= err.line <= len(source_lines):
        return []
    text = source_lines[err.line - 1].rstrip("\r\n")
    # Conserva los tabuladores del prefijo para que el '^' quede alineado.
    prefix = "".join("\t" if c == "\t" else " " for c in text[: err.column - 1])
    return [f"    {text}", f"    {prefix}^"]


def format_report(errors: list[LexError], source: str = "", verbose: bool = False) -> str:
    """Construye el texto de la sección 'Error List:'."""
    lines = ["Error List:"]
    source_lines = source.splitlines() if verbose else []
    for err in errors:
        lines.append(str(err))
        if verbose:
            lines.extend(_context(source_lines, err))
    return "\n".join(lines)
