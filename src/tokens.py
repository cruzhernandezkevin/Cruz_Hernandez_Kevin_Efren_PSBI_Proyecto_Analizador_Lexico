# ── tokens.py ────────────────────────────────────────────────────────────────
# Módulo 4.1 — Definición de tokens y palabras reservadas de Cotiza.
#
# Aquí vive TODO lo que identifica a un token: su tipo (TokenType), el conjunto
# de palabras reservadas (KEYWORDS) y la estructura Token. Ningún otro módulo
# debe "inventar" nombres de categorías: siempre se importan de aquí.
#
# ALCANCE: este proyecto es SOLO un analizador léxico. No existe parser, AST,
# análisis semántico ni intérprete. Un Token es únicamente "qué es" y "dónde está".

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Categorías léxicas reconocidas por el lexer de Cotiza."""

    # Palabras reservadas e identificadores
    KEYWORD      = auto()   # cotizacion, producto, si, sino, ...
    IDENTIFIER   = auto()   # subtotal, tasa_iva, cliente_frecuente, x2

    # Literales
    NUMBER_INT   = auto()   # 0, 42, 1500
    NUMBER_FLOAT = auto()   # 3.14, 1899.90, 0.16
    STRING       = auto()   # "Silla ergonomica"

    # Símbolos
    OPERATOR     = auto()   # + - * / % = == != < > <= >= && || !
    DELIMITER    = auto()   # ; , ( ) { } [ ]


# Palabras reservadas (sensibles a mayúsculas). El lexer primero reconoce un
# IDENTIFIER con la regla general y después reclasifica a KEYWORD si el lexema
# está en este conjunto. Así "cliente_frecuente" sigue siendo un IDENTIFIER
# aunque empiece con la palabra reservada "cliente".
KEYWORDS: frozenset[str] = frozenset({
    # Estructura del documento
    "cotizacion", "cliente", "producto", "servicio", "definir",
    # Atributos de una línea de cotización
    "cantidad", "precio", "descuento", "impuesto",
    # Control de flujo y salida
    "si", "sino", "mostrar",
    # Literales lógicos
    "verdadero", "falso",
})

# Conjuntos de símbolos (los usan rules.py y la documentación).
OPERATORS: tuple[str, ...] = (
    "==", "!=", "<=", ">=", "&&", "||",          # de dos caracteres
    "+", "-", "*", "/", "%", "=", "<", ">", "!",  # de un carácter
)
DELIMITERS: tuple[str, ...] = (";", ",", "(", ")", "{", "}", "[", "]")


@dataclass(frozen=True)
class Token:
    """Unidad léxica reconocida, con su ubicación en el archivo fuente."""

    index:  int         # posición dentro de la lista de tokens (empieza en 1)
    type:   TokenType   # categoría léxica
    value:  str         # lexema (para STRING: contenido sin las comillas)
    line:   int         # línea del primer carácter (empieza en 1)
    column: int         # columna del primer carácter (empieza en 1)

    def __str__(self) -> str:
        # Formato pedido por la especificación:  1: (KEYWORD, "si")
        return f'{self.index}: ({self.type.name}, "{self.value}")'

    def with_position(self) -> str:
        """Igual que __str__ pero agrega línea:columna (modo --verbose)."""
        return f"{self} @ {self.line}:{self.column}"
