# ── test_lexer.py ────────────────────────────────────────────────────────────
# Pruebas automáticas del analizador léxico de Cotiza (solo biblioteca estándar).
#
# Ejecutar desde la raíz del repositorio:
#     python -m unittest discover -s tests -v
#
# Cubren: (1) los archivos de tests/valid y tests/invalid, con la ubicación
# exacta (línea, columna) de cada error esperado; (2) los casos ambiguos del
# lenguaje que se resuelven por "máxima coincidencia".

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from errors import ErrorKind as K          # noqa: E402
from lexer import Lexer                    # noqa: E402
from main import analyze                   # noqa: E402


def lex(source: str):
    return Lexer(source).tokenize()


def lex_file(relative: str):
    return lex((ROOT / relative).read_text(encoding="utf-8"))


def kinds(source: str):
    """Lista de (TIPO, valor) de los tokens de `source`."""
    tokens, _ = lex(source)
    return [(t.type.name, t.value) for t in tokens]


def errs(source_or_tuple):
    """Lista de (línea, columna, tipo) de los errores."""
    _, errors = source_or_tuple if isinstance(source_or_tuple, tuple) else lex(source_or_tuple)
    return [(e.line, e.column, e.kind) for e in errors]


class ArchivosValidos(unittest.TestCase):
    def test_programas_validos_sin_errores(self):
        esperados = {
            "tests/valid/programa1.cotz": 53,
            "tests/valid/programa2.cotz": 80,
            "tests/valid/programa3.cotz": 23,
        }
        for ruta, n_tokens in esperados.items():
            with self.subTest(ruta):
                tokens, errores = lex_file(ruta)
                self.assertEqual(errores, [])
                self.assertEqual(len(tokens), n_tokens)

    def test_indices_consecutivos(self):
        tokens, _ = lex_file("tests/valid/programa1.cotz")
        self.assertEqual([t.index for t in tokens], list(range(1, len(tokens) + 1)))

    def test_programa3_palabra_reservada_vs_identificador(self):
        tokens, _ = lex_file("tests/valid/programa3.cotz")
        pares = [(t.type.name, t.value) for t in tokens]
        self.assertIn(("IDENTIFIER", "cantidad2"), pares)
        self.assertIn(("IDENTIFIER", "cliente_frecuente"), pares)
        self.assertIn(("IDENTIFIER", "Si"), pares)      # distingue mayúsculas
        self.assertIn(("KEYWORD", "cliente"), pares)
        self.assertIn(("STRING", ""), pares)            # cadena vacía


class ArchivosInvalidos(unittest.TestCase):
    def test_errores1_simbolos_desconocidos(self):
        self.assertEqual(errs(lex_file("tests/invalid/errores1.cotz")), [
            (2, 8, K.UNKNOWN_SYMBOL),    # $
            (3, 12, K.UNKNOWN_SYMBOL),   # #
            (4, 7, K.UNKNOWN_SYMBOL),    # @
            (4, 11, K.UNKNOWN_SYMBOL),   # ~
            (4, 15, K.UNKNOWN_SYMBOL),   # ^
            (5, 7, K.UNKNOWN_SYMBOL),    # &
            (5, 11, K.UNKNOWN_SYMBOL),   # |
            (6, 7, K.UNKNOWN_SYMBOL),    # .
        ])

    def test_errores2_identificadores_invalidos(self):
        self.assertEqual(errs(lex_file("tests/invalid/errores2.cotz")), [
            (2, 1, K.INVALID_IDENTIFIER),   # 123abc
            (3, 5, K.INVALID_IDENTIFIER),   # @total
            (4, 1, K.INVALID_IDENTIFIER),   # mi$var
            (5, 1, K.INVALID_IDENTIFIER),   # canción
            (6, 1, K.INVALID_IDENTIFIER),   # 9a
            (6, 6, K.INVALID_IDENTIFIER),   # 1_000
        ])

    def test_errores3_mezcla(self):
        self.assertEqual(errs(lex_file("tests/invalid/errores3.cotz")), [
            (2, 5, K.MALFORMED_NUMBER),      # 3.
            (2, 10, K.MALFORMED_NUMBER),     # .5
            (3, 5, K.MALFORMED_NUMBER),      # 1.2.3
            (3, 13, K.MALFORMED_NUMBER),     # 3.14abc
            (4, 5, K.UNTERMINATED_STRING),
            (5, 13, K.INVALID_ESCAPE),       # \q
            (6, 8, K.UNKNOWN_SYMBOL),        # $
            (8, 1, K.UNTERMINATED_COMMENT),
        ])

    def test_el_analisis_continua_despues_de_un_error(self):
        # En errores3.cotz, 'f = 8;' (línea 7) está entre dos errores y debe tokenizarse.
        tokens, _ = lex_file("tests/invalid/errores3.cotz")
        linea7 = [(t.type.name, t.value) for t in tokens if t.line == 7]
        self.assertEqual(linea7, [("IDENTIFIER", "f"), ("OPERATOR", "="),
                                  ("NUMBER_INT", "8"), ("DELIMITER", ";")])


class CasosAmbiguos(unittest.TestCase):
    def test_float_no_se_parte(self):
        self.assertEqual(kinds("3.14"), [("NUMBER_FLOAT", "3.14")])

    def test_entero_y_flotante_juntos(self):
        self.assertEqual(kinds("1+2.5"), [("NUMBER_INT", "1"), ("OPERATOR", "+"),
                                          ("NUMBER_FLOAT", "2.5")])

    def test_division_vs_comentario(self):
        self.assertEqual(kinds("a / b"), [("IDENTIFIER", "a"), ("OPERATOR", "/"),
                                          ("IDENTIFIER", "b")])
        self.assertEqual(kinds("a // todo esto se ignora"), [("IDENTIFIER", "a")])
        self.assertEqual(kinds("a /* x */ b"), [("IDENTIFIER", "a"), ("IDENTIFIER", "b")])

    def test_operadores_de_dos_caracteres(self):
        for op in ["==", "!=", "<=", ">=", "&&", "||"]:
            with self.subTest(op):
                self.assertEqual(kinds(f"a {op} b")[1], ("OPERATOR", op))

    def test_igual_simple_y_doble(self):
        self.assertEqual(kinds("= =="), [("OPERATOR", "="), ("OPERATOR", "==")])

    def test_ampersand_suelto_es_error(self):
        self.assertEqual(errs("a & b"), [(1, 3, K.UNKNOWN_SYMBOL)])

    def test_palabra_reservada_vs_identificador_largo(self):
        self.assertEqual(kinds("si siempre sino"), [("KEYWORD", "si"),
                                                     ("IDENTIFIER", "siempre"),
                                                     ("KEYWORD", "sino")])

    def test_cadena_devuelve_contenido_sin_comillas(self):
        self.assertEqual(kinds('"hola mundo"'), [("STRING", "hola mundo")])

    def test_numero_negativo_son_dos_tokens(self):
        self.assertEqual(kinds("-5"), [("OPERATOR", "-"), ("NUMBER_INT", "5")])


class SalidasEsperadas(unittest.TestCase):
    """Cada entrada .cotz tiene su salida esperada en un .txt a su lado
    (programa1.cotz → programa1_salida.txt). La prueba compara EXACTAMENTE el
    reporte que imprime la línea de comandos con ese archivo."""

    def test_salida_coincide_con_el_archivo_txt(self):
        entradas = sorted(ROOT.glob("tests/*/*.cotz"))
        self.assertEqual(len(entradas), 6)
        for entrada in entradas:
            with self.subTest(entrada.name):
                salida_txt = entrada.with_name(entrada.stem + "_salida.txt")
                self.assertTrue(salida_txt.exists(), f"falta {salida_txt.name}")
                esperado = salida_txt.read_text(encoding="utf-8").replace("\r\n", "\n")
                reporte, _ = analyze(entrada.read_text(encoding="utf-8"))
                self.assertEqual(reporte, esperado)

    def test_codigo_de_salida(self):
        self.assertEqual(analyze("x = 1;")[1], 0)
        self.assertEqual(analyze("x = $;")[1], 1)


class Ubicacion(unittest.TestCase):
    def test_columna_con_tabulador_cuenta_uno(self):
        self.assertEqual(errs("\tx = $;"), [(1, 6, K.UNKNOWN_SYMBOL)])

    def test_saltos_de_linea_windows(self):
        self.assertEqual(errs("a = 1;\r\nb = $;\r\n"), [(2, 5, K.UNKNOWN_SYMBOL)])

    def test_archivo_vacio(self):
        self.assertEqual(lex(""), ([], []))

    def test_sin_salto_de_linea_final(self):
        self.assertEqual(kinds("mostrar(x)")[-1], ("DELIMITER", ")"))


if __name__ == "__main__":
    unittest.main()
