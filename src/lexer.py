# ── lexer.py ─────────────────────────────────────────────────────────────────
# Módulo 4.3 — Lógica del analizador léxico de Cotiza.
#
# Recibe el texto fuente y produce DOS listas independientes:
#     tokens  : list[Token]     (en orden de aparición)
#     errors  : list[LexError]  (con línea, columna y descripción)
#
# Algoritmo (idéntico al de Flex): en cada posición se prueban todas las reglas
# de rules.RULES y se toma el lexema MÁS LARGO ("máxima coincidencia"); si hay
# empate gana la regla declarada primero. Tras un error el lexer consume el
# lexema defectuoso completo y SIGUE: nunca se detiene por un error léxico.
#
# ALCANCE: solo análisis léxico. Este módulo no valida la gramática del
# lenguaje (no sabe si "si" va seguido de una condición): eso sería un parser.

from bisect import bisect_right

import errors as err
from errors import ErrorKind, LexError
from rules import RULES, Action, Rule
from tokens import KEYWORDS, Token, TokenType

# Escapes válidos dentro de una cadena: \n \t \r \" \\
_VALID_ESCAPES = frozenset('ntr"\\')


class Lexer:
    def __init__(self, source: str) -> None:
        self.source = source
        # Posición (índice) donde empieza cada línea → permite convertir un
        # índice absoluto en (línea, columna) con una búsqueda binaria.
        self._line_starts = [0] + [i + 1 for i, c in enumerate(source) if c == "\n"]
        self.tokens: list[Token] = []
        self.errors: list[LexError] = []

    # ── Utilidades de posición ───────────────────────────────────────────────
    def _position(self, offset: int) -> tuple[int, int]:
        """Índice absoluto → (línea, columna), ambos desde 1. Tab cuenta 1 columna."""
        line = bisect_right(self._line_starts, offset)
        column = offset - self._line_starts[line - 1] + 1
        return line, column

    # ── Máxima coincidencia ──────────────────────────────────────────────────
    def _longest_match(self, pos: int) -> tuple[Rule, str]:
        best_rule: Rule | None = None
        best_len = 0
        for rule in RULES:
            m = rule.pattern.match(self.source, pos)
            if m is None:
                continue
            length = m.end() - pos
            if length > best_len:          # '>' estricto: en empate gana la primera regla
                best_rule, best_len = rule, length
        # UNKNOWN_SYMBOL acepta cualquier carácter, así que siempre hay match.
        assert best_rule is not None
        return best_rule, self.source[pos:pos + best_len]

    # ── Registro de resultados ───────────────────────────────────────────────
    def _add_error(self, offset: int, kind_and_msg: tuple[ErrorKind, str]) -> None:
        kind, message = kind_and_msg
        line, column = self._position(offset)
        self.errors.append(LexError(line, column, kind, message))

    def _add_token(self, ttype: TokenType, value: str, offset: int) -> None:
        line, column = self._position(offset)
        self.tokens.append(Token(len(self.tokens) + 1, ttype, value, line, column))

    def _check_string_escapes(self, lexeme: str, offset: int) -> None:
        """Reporta (sin detener el análisis) los escapes inválidos de una cadena."""
        inner = lexeme[1:-1]
        i = 0
        while i < len(inner):
            if inner[i] == "\\":
                nxt = inner[i + 1]              # existe: la regla STRING lo garantiza
                if nxt not in _VALID_ESCAPES:
                    # +1 por la comilla de apertura
                    self._add_error(offset + 1 + i, err.invalid_escape("\\" + nxt))
                i += 2
            else:
                i += 1

    def _handle_error_rule(self, rule: Rule, lexeme: str, offset: int) -> None:
        kind = rule.error_kind
        if kind is ErrorKind.UNKNOWN_SYMBOL:
            self._add_error(offset, err.unknown_symbol(lexeme))
        elif kind is ErrorKind.INVALID_IDENTIFIER:
            self._add_error(offset, err.classify_invalid_word(lexeme))
        elif kind is ErrorKind.MALFORMED_NUMBER:
            self._add_error(offset, err.classify_malformed_number(lexeme))
        elif kind is ErrorKind.UNTERMINATED_STRING:
            self._add_error(offset, err.unterminated_string())
        elif kind is ErrorKind.UNTERMINATED_COMMENT:
            self._add_error(offset, err.unterminated_comment())

    # ── Bucle principal ──────────────────────────────────────────────────────
    def tokenize(self) -> tuple[list[Token], list[LexError]]:
        pos, end = 0, len(self.source)
        while pos < end:
            rule, lexeme = self._longest_match(pos)
            start, pos = pos, pos + len(lexeme)   # siempre avanza ≥ 1 carácter

            if rule.action is Action.SKIP:
                continue

            if rule.action is Action.ERROR:
                self._handle_error_rule(rule, lexeme, start)
                continue

            # Action.TOKEN
            if rule.token_type is TokenType.IDENTIFIER and lexeme in KEYWORDS:
                self._add_token(TokenType.KEYWORD, lexeme, start)
            elif rule.token_type is TokenType.STRING:
                self._check_string_escapes(lexeme, start)
                self._add_token(TokenType.STRING, lexeme[1:-1], start)  # sin comillas
            else:
                self._add_token(rule.token_type, lexeme, start)

        return self.tokens, self.errors
