# Cotiza — Analizador Léxico

**Cotiza** es un lenguaje para describir cotizaciones (cliente, productos, servicios, descuentos e impuestos), con archivos `.cotz`. Este repositorio contiene únicamente su **analizador léxico** en Python: convierte un archivo fuente en una lista numerada de tokens o reporta errores léxicos con línea, columna y descripción (sin parser, AST ni ejecución).

## Información del Curso

- **Materia:** [Programación de Sistemas de Base I]
- **Institución:** [Universidad Autónoma de Tamaulipas - Facultad de Ingeniería Tampico]
- **Semestre:** [8vo semestre]
- **Profesor:** [Muñoz Quintero Dante Adolfo]

## Integrantes del Equipo

| Nombre | Matrícula |
|---|---|
| Arguelles Obregón René | 2223330135 |
| Cruz Hernández Kevin Efrén | 2193330139 |
| García Salas Yahir Misael | 2213332161 |
| Izaguirre Cortes Emanuel | 2223330168 |

## Descripción del Lenguaje

Un programa Cotiza es una secuencia de sentencias terminadas en `;` y bloques entre `{ }`. Las palabras reservadas están en español y distinguen mayúsculas de minúsculas.

```
cotizacion "COT-2026-001" {
    cliente "Clinica Dental Sonrisa";
    definir tasa_iva = 0.16;

    producto "Silla ergonomica" cantidad 4 precio 1899.90;
    servicio "Instalacion" precio 350;

    // Descuento por volumen
    si subtotal >= 5000 && cliente_frecuente {
        descuento 5;
    } sino {
        descuento 0;
    }

    mostrar(total);
}
```

> El lexer **no valida** que esta estructura sea correcta (por ejemplo, que `si` lleve una condición): eso corresponde a un analizador sintáctico, que está fuera del alcance de este proyecto. El lexer solo garantiza que cada fragmento del texto sea un token válido o un error léxico localizado.

Decisiones léxicas relevantes:

- `-5` produce dos tokens (`-` y `5`); el signo negativo no es parte del número.
- Los comentarios son `// hasta fin de línea` y `/* de bloque */` (no anidables). `#` **no** es comentario: es un símbolo desconocido.
- Los identificadores son solo ASCII; `canción` es un identificador inválido.
- Las cadenas no pueden abarcar varias líneas. Escapes válidos: `\n` `\t` `\r` `\"` `\\`.

## Tokens Reconocidos

| Categoría | Descripción | Patrón (expresión regular) |
|---|---|---|
| `KEYWORD` | Palabras reservadas: `cotizacion` `cliente` `producto` `servicio` `definir` `cantidad` `precio` `descuento` `impuesto` `si` `sino` `mostrar` `verdadero` `falso` | `[A-Za-z_][A-Za-z0-9_]*` si el lexema está en la lista |
| `IDENTIFIER` | Nombres de variables | `[A-Za-z_][A-Za-z0-9_]*` |
| `NUMBER_INT` | Entero | `[0-9]+` |
| `NUMBER_FLOAT` | Flotante (dígitos a ambos lados del punto) | `[0-9]+\.[0-9]+` |
| `STRING` | Cadena entre comillas dobles | `"([^"\\\n]\|\\[^\n])*"` |
| `OPERATOR` | Aritméticos, relacionales y lógicos | `== != <= >= && \|\| + - * / % = < > !` |
| `DELIMITER` | Separadores y agrupadores | `; , ( ) { } [ ]` |
| *(descartados)* | Espacios, `// comentario`, `/* comentario */` | — |

**Errores léxicos detectados** (el análisis continúa después de cada uno):

| Error | Ejemplos |
|---|---|
| Símbolo desconocido | `$` `@` `#` `~` `^` `.` y `&` / `\|` sueltos |
| Identificador inválido | `123abc` `@total` `mi$var` `canción` `1_000` |
| Número mal formado | `3.` `.5` `1.2.3` `3.14abc` |
| Cadena sin cerrar | `"hola` |
| Escape inválido | `"a\q"` |
| Comentario de bloque sin cerrar | `/* nunca termina` |

## Cómo Ejecutar

**Requisitos:** Python 3.10 o superior. No requiere instalar ninguna biblioteca.

1. Clona o descarga el repositorio y abre una terminal en su carpeta raíz:
   ```bash
   git clone https://github.com/cruzhernandezkevin/Cruz_Hernandez_Kevin_Efren_PSBI_Proyecto_Analizador_Lexico.git
   cd Cruz_Hernandez_Kevin_Efren_PSBI_Proyecto_Analizador_Lexico
   ```
2. Comprueba la versión de Python:
   ```bash
   python --version
   ```
   (En Linux/macOS puede ser `python3`.)
3. Ejecuta el lexer indicando la ruta de un archivo fuente:
   ```bash
   python src/main.py tests/valid/programa1.cotz
   ```
4. Opcional: agrega `--verbose` (o `-v`) para ver la línea:columna de cada token y la línea de código con una marca `^` en cada error:
   ```bash
   python src/main.py tests/invalid/errores1.cotz --verbose
   ```
5. Opcional: guarda además el resultado en un archivo de texto con `-o`:
   ```bash
   python src/main.py tests/valid/programa1.cotz -o resultado.txt
   ```
6. Para correr las pruebas automáticas:
   ```bash
   python -m unittest discover -s tests -v
   ```

**Código de salida:** `0` sin errores léxicos, `1` con errores léxicos, `2` archivo inexistente o ilegible.

**En PyCharm:** *Run → Edit Configurations →* Script path: `src/main.py`, Parameters: `tests/valid/programa1.cotz`, Working directory: la carpeta raíz del proyecto.

## Ejemplos de Uso

**Entrada** (`ejemplo.cotz`):

```
producto "Silla" cantidad 4 precio 1899.90;
si total >= 5000 && !pagado { descuento 5; }
```

**Salida:**

```
Token List:
1: (KEYWORD, "producto")
2: (STRING, "Silla")
3: (KEYWORD, "cantidad")
4: (NUMBER_INT, "4")
5: (KEYWORD, "precio")
6: (NUMBER_FLOAT, "1899.90")
7: (DELIMITER, ";")
8: (KEYWORD, "si")
9: (IDENTIFIER, "total")
10: (OPERATOR, ">=")
11: (NUMBER_INT, "5000")
12: (OPERATOR, "&&")
13: (OPERATOR, "!")
14: (IDENTIFIER, "pagado")
15: (DELIMITER, "{")
16: (KEYWORD, "descuento")
17: (NUMBER_INT, "5")
18: (DELIMITER, ";")
19: (DELIMITER, "}")

No lexical errors found.

Summary: 19 token(s), 0 lexical error(s).
```

**Entrada con errores** (`errores.cotz`):

```
x = 10 $ 2;
123abc = 5;
y = 3. + 1;
```

**Salida:**

```
Token List:
1: (IDENTIFIER, "x")
2: (OPERATOR, "=")
3: (NUMBER_INT, "10")
4: (NUMBER_INT, "2")
5: (DELIMITER, ";")
6: (OPERATOR, "=")
7: (NUMBER_INT, "5")
8: (DELIMITER, ";")
9: (IDENTIFIER, "y")
10: (OPERATOR, "=")
11: (OPERATOR, "+")
12: (NUMBER_INT, "1")
13: (DELIMITER, ";")

Error List:
Line 1, Column 8: Unknown symbol '$' detected.
Line 2, Column 1: Invalid identifier '123abc': an identifier cannot start with a digit.
Line 3, Column 5: Malformed number '3.': a decimal number needs at least one digit after the '.'.

Summary: 13 token(s), 3 lexical error(s).
```

El lexer no se detiene en el primer error: los tokens válidos del resto del archivo se reconocen igualmente.

## Archivos de Entrada y Salida

Las entradas de prueba son archivos de texto plano UTF-8 con la extensión del lenguaje (`.cotz`). Junto a cada una está su **salida esperada en un archivo `.txt`** (`<nombre>_salida.txt`), generada con el propio lexer, y las pruebas automáticas comparan la salida real contra esos archivos.

| Entrada | Salida esperada | Qué cubre |
|---|---|---|
| `tests/valid/programa1.cotz` | `tests/valid/programa1_salida.txt` | Cotización completa, sin errores |
| `tests/valid/programa2.cotz` | `tests/valid/programa2_salida.txt` | Expresiones, flotantes y listas |
| `tests/valid/programa3.cotz` | `tests/valid/programa3_salida.txt` | Cadenas con escapes, comentarios, palabras reservadas vs identificadores |
| `tests/invalid/errores1.cotz` | `tests/invalid/errores1_salida.txt` | Símbolos desconocidos |
| `tests/invalid/errores2.cotz` | `tests/invalid/errores2_salida.txt` | Identificadores inválidos |
| `tests/invalid/errores3.cotz` | `tests/invalid/errores3_salida.txt` | Números mal formados, cadena y comentario sin cerrar |

El lexer también acepta archivos `.txt` como entrada.

## Estructura del Repositorio

```
analizador-lexico-cotiza/
├── README.md
├── .gitignore
├── LICENSE
├── src/
│   ├── main.py      # punto de entrada (CLI)
│   ├── lexer.py     # lógica central: máxima coincidencia + recuperación de errores
│   ├── rules.py     # expresiones regulares de cada categoría
│   ├── tokens.py    # tipos de token, palabras reservadas, clase Token
│   └── errors.py    # errores léxicos y sus mensajes
├── grammar/
│   └── cotiza.l     # gramática léxica en notación Flex (referencia)
├── tests/
│   ├── valid/       # programa1-3.cotz + programa1-3_salida.txt
│   ├── invalid/     # errores1-3.cotz + errores1-3_salida.txt
│   └── test_lexer.py
├── docs/
│   ├── entregable_final.pdf
│   ├── diagrama_automata.png
│   └── diagrama_automata.dot   # fuente Graphviz del diagrama
└── capturas/        # captura01.png ... captura_n.png
```

## Licencia

Distribuido bajo la licencia MIT. Consulta el archivo [LICENSE](LICENSE).
