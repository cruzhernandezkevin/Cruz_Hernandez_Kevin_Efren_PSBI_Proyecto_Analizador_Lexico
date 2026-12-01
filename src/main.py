# ── main.py ──────────────────────────────────────────────────────────────────
# Punto de entrada del Analizador Léxico de Cotiza.
#
# Uso:
#     python src/main.py <archivo.cotz>
#     python src/main.py <archivo.cotz> --verbose          (posiciones y contexto)
#     python src/main.py <archivo.cotz> -o salida.txt      (además guarda el resultado)
#
# Códigos de salida:   0 = sin errores léxicos
#                      1 = se encontraron errores léxicos
#                      2 = uso incorrecto o archivo ilegible
#
# ALCANCE: únicamente análisis léxico. Se imprime la lista de tokens y la lista
# de errores; no hay parser, AST ni ejecución del programa.

import argparse
import sys
from pathlib import Path

from errors import format_report
from lexer import Lexer

# Extensiones que se aceptan sin aviso: la del lenguaje y texto plano.
EXTENSIONS = (".cotz", ".txt")


def analyze(source: str, verbose: bool = False) -> tuple[str, int]:
    """Analiza `source` y devuelve (texto del reporte, código de salida).

    Es la única función que da formato a la salida: la usan tanto la línea de
    comandos como las pruebas automáticas, así lo que se prueba es exactamente
    lo que ve el usuario.
    """
    tokens, errors = Lexer(source).tokenize()
    lines = ["Token List:"]

    # ── Token List ───────────────────────────────────────────────────────────
    if tokens:
        lines.extend(tok.with_position() if verbose else str(tok) for tok in tokens)
    else:
        lines.append("(no tokens)")

    # ── Error List ───────────────────────────────────────────────────────────
    lines.append("")
    if errors:
        lines.append(format_report(errors, source, verbose))
    else:
        lines.append("No lexical errors found.")

    lines.append("")
    lines.append(f"Summary: {len(tokens)} token(s), {len(errors)} lexical error(s).")
    return "\n".join(lines) + "\n", (1 if errors else 0)


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="main.py",
        description="Analizador léxico del lenguaje Cotiza (archivos .cotz).",
    )
    p.add_argument("archivo", help="ruta del archivo fuente (.cotz)")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="muestra línea:columna de cada token y el código fuente en cada error")
    p.add_argument("-o", "--output", metavar="SALIDA.txt",
                   help="guarda también el resultado en este archivo de texto (UTF-8)")
    return p


def main() -> int:
    args = build_arg_parser().parse_args()
    path = Path(args.archivo)

    # Que los acentos se vean bien aunque la consola no sea UTF-8 (p. ej. Windows).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    if path.suffix not in EXTENSIONS:
        print(f"Aviso: se esperaba un archivo '.cotz', se recibió '{path.name}'.",
              file=sys.stderr)

    try:
        source = path.read_text(encoding="utf-8-sig")   # utf-8-sig ignora un BOM inicial
    except FileNotFoundError:
        print(f"Error: no se encontró el archivo '{path}'.", file=sys.stderr)
        return 2
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error: no se pudo leer '{path}' como texto UTF-8 ({exc}).", file=sys.stderr)
        return 2

    report, exit_code = analyze(source, args.verbose)
    print(report, end="")

    if args.output:
        try:
            # newline="\n": mismo archivo en Windows, Linux y macOS.
            Path(args.output).write_text(report, encoding="utf-8", newline="\n")
        except OSError as exc:
            print(f"Error: no se pudo escribir '{args.output}' ({exc}).", file=sys.stderr)
            return 2
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
