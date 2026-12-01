# ── rules.py ─────────────────────────────────────────────────────────────────
# Módulo 4.2 — Reglas léxicas de Cotiza (expresiones regulares).
#
# Todas las expresiones regulares del lenguaje están centralizadas aquí, como
# una lista de reglas con nombre. Reflejan 1:1 el archivo grammar/cotiza.l.
#
# ESTRATEGIA DE DESEMPATE — "máxima coincidencia" (igual que Flex):
#   1. El lexer prueba TODAS las reglas en la posición actual.
#   2. Gana la regla cuyo lexema es MÁS LARGO.
#   3. Si dos reglas empatan en longitud, gana la que está declarada PRIMERO.
# Por eso el orden de esta lista solo importa en los empates; los casos
# ambiguos del lenguaje se resuelven por longitud:
#
#       3.14     FLOAT(4) gana a INT(1)          → no se parte en 3 . 14
#       123abc   INVALID_WORD(6) gana a INT(3)   → error de identificador
#       //       LINE_COMMENT(2) gana a '/'(1)   → comentario, no división
#       ==       OPERATOR(2) gana a '='(1)
#       &        solo lo reconoce UNKNOWN (un '&' suelto no es operador)
#
# Todas las expresiones se compilan con re.ASCII: así \s es solo espacio ASCII y
# letras como 'ñ' NO cuentan como letra de identificador (son símbolo ilegal).

import re
from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional

from errors import ErrorKind
from tokens import TokenType


class Action(Enum):
    SKIP  = auto()   # se consume y se descarta (espacios, comentarios)
    TOKEN = auto()   # produce un Token
    ERROR = auto()   # produce un LexError y el análisis continúa


@dataclass(frozen=True)
class Rule:
    name:       str
    pattern:    re.Pattern
    action:     Action
    token_type: Optional[TokenType] = None   # solo para TOKEN
    error_kind: Optional[ErrorKind] = None   # solo para ERROR


# ── Piezas reutilizables ─────────────────────────────────────────────────────
W = r"[A-Za-z0-9_]"                        # carácter "de palabra"
# B = cualquier carácter que NO pertenece al lenguaje: no es espacio, ni
# palabra, ni punto, ni comilla, ni símbolo válido de operador/delimitador.
B = r'[^\sA-Za-z0-9_."+\-*/%=!<>&|;,(){}\[\]]'
WB = rf"(?:{W}|{B})"                       # carácter de palabra o ilegal

_FLAGS = re.ASCII


def _r(name: str, regex: str, action: Action,
       token_type: Optional[TokenType] = None,
       error_kind: Optional[ErrorKind] = None) -> Rule:
    return Rule(name, re.compile(regex, _FLAGS), action, token_type, error_kind)


# ── Tabla de reglas (el orden solo desempata longitudes iguales) ─────────────
RULES: list[Rule] = [

    # 1) Se descartan ----------------------------------------------------------
    _r("WHITESPACE",    r"\s+",                              Action.SKIP),
    _r("LINE_COMMENT",  r"//[^\n]*",                         Action.SKIP),
    _r("BLOCK_COMMENT", r"/\*[\s\S]*?\*/",                   Action.SKIP),

    # 2) Comentario de bloque sin cerrar: solo coincide si NO existe un '*/'
    #    más adelante; consume hasta el fin del archivo.
    _r("UNTERMINATED_COMMENT", r"/\*(?![\s\S]*?\*/)[\s\S]*",
       Action.ERROR, error_kind=ErrorKind.UNTERMINATED_COMMENT),

    # 3) Cadenas ---------------------------------------------------------------
    #    Contenido: cualquier cosa salvo comilla, '\' o salto de línea; o un
    #    escape '\x' (cualquier x salvo salto de línea).
    _r("STRING",        r'"(?:[^"\\\n]|\\[^\n])*"',          Action.TOKEN, TokenType.STRING),
    #    Sin comilla de cierre en la línea: gana STRING (más larga) si existe.
    _r("UNTERMINATED_STRING", r'"(?:[^"\\\n]|\\[^\n])*\\?',
       Action.ERROR, error_kind=ErrorKind.UNTERMINATED_STRING),

    # 4) Números mal formados (deben ir antes que FLOAT / INT solo por claridad;
    #    la longitud ya los hace ganar cuando corresponde) ----------------------
    _r("MALFORMED_NUMBER",
       r"[0-9]+(?:\.[0-9]*){2,}"                 # 1.2.3   1.2.   3..4
       r"|[0-9]+\.(?![0-9])"                     # 3.      (sin dígitos después)
       r"|\.[0-9]+"                              # .5      (sin dígitos antes)
       r"|[0-9]+\.[0-9]+[A-Za-z_][A-Za-z0-9_]*", # 3.14abc (letras pegadas)
       Action.ERROR, error_kind=ErrorKind.MALFORMED_NUMBER),

    # 5) Números válidos ------------------------------------------------------
    _r("NUMBER_FLOAT",  r"[0-9]+\.[0-9]+",                   Action.TOKEN, TokenType.NUMBER_FLOAT),
    _r("NUMBER_INT",    r"[0-9]+",                           Action.TOKEN, TokenType.NUMBER_INT),

    # 6) "Palabra" inválida: o bien empieza con dígito y sigue con letra/_
    #    (123abc), o mezcla caracteres de palabra con caracteres ilegales
    #    (@var, a$b, canción). Una racha solo de ilegales (p. ej. '$') NO entra
    #    aquí: la toma UNKNOWN_SYMBOL.
    _r("INVALID_WORD",
       rf"[0-9]{W}*[A-Za-z_]{WB}*"               # empieza con dígito + letra/_
       rf"|{B}+{W}{WB}*"                         # ilegales y luego palabra
       rf"|{W}+{B}{WB}*",                        # palabra y luego ilegales
       Action.ERROR, error_kind=ErrorKind.INVALID_IDENTIFIER),

    # 7) Identificador (se reclasifica a KEYWORD en lexer.py) ------------------
    _r("IDENTIFIER",    r"[A-Za-z_][A-Za-z0-9_]*",           Action.TOKEN, TokenType.IDENTIFIER),

    # 8) Operadores y delimitadores -------------------------------------------
    _r("OPERATOR",      r"==|!=|<=|>=|&&|\|\||[+\-*/%=<>!]", Action.TOKEN, TokenType.OPERATOR),
    _r("DELIMITER",     r"[;,(){}\[\]]",                     Action.TOKEN, TokenType.DELIMITER),

    # 9) Comodín: cualquier otro carácter es un símbolo desconocido ------------
    #    (siempre al final: solo gana si ninguna otra regla coincide, o empata
    #    en longitud 1 y fue declarada antes).
    _r("UNKNOWN_SYMBOL", r"[\s\S]",
       Action.ERROR, error_kind=ErrorKind.UNKNOWN_SYMBOL),
]
