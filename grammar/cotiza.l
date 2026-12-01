/* ============================================================================
 * cotiza.l — Especificación léxica formal de Cotiza (notación Flex)
 *
 * Es la contraparte formal de src/rules.py: las mismas categorías, las mismas
 * expresiones regulares y la misma estrategia de desempate (Flex y el lexer en
 * Python usan "máxima coincidencia"; en empate gana la regla declarada primero).
 *
 * NOTA: la implementación EJECUTABLE del proyecto es src/ (Python). Este archivo
 * documenta la gramática léxica en un formato estándar; es una especificación
 * de referencia y no forma parte del flujo de ejecución del proyecto.
 *
 * ALCANCE: solo análisis léxico. No hay reglas sintácticas.
 * ========================================================================== */

%{
#include <stdio.h>

int line = 1, col = 1, tok_index = 0;
int tok_line, tok_col;          /* inicio del lexema actual                    */
int cmt_line, cmt_col;          /* inicio de un comentario de bloque abierto   */

/* Se ejecuta antes de CADA acción: guarda dónde empieza el lexema y avanza
 * línea/columna carácter por carácter (la tabulación cuenta como 1 columna). */
static void advance(const char *s, int n) {
    for (int i = 0; i < n; i++) {
        if (s[i] == '\n') { line++; col = 1; } else { col++; }
    }
}
#define YY_USER_ACTION  tok_line = line; tok_col = col; advance(yytext, yyleng);

#define EMIT(NAME) \
    printf("%d: (%s, \"%s\")\n", ++tok_index, NAME, yytext)
#define ERR(...) \
    do { printf("Line %d, Column %d: ", tok_line, tok_col); \
         printf(__VA_ARGS__); printf("\n"); } while (0)
%}

%option noyywrap
%x BLOCK_COMMENT

/* ── Definiciones ────────────────────────────────────────────────────────── */
DIGIT   [0-9]
LETTER  [A-Za-z_]
W       [A-Za-z0-9_]
/* B = carácter ajeno al lenguaje: ni espacio, ni palabra, ni '.', ni comilla,
 *     ni símbolo válido de operador/delimitador. */
B       [^ \t\r\n\f\v A-Za-z0-9_."+\-*/%=!<>&|;,(){}\[\]]
WB      ({W}|{B})

ID      {LETTER}{W}*
INT     {DIGIT}+
FLOAT   {DIGIT}+"."{DIGIT}+

STR_BODY  ([^"\\\n]|\\[^\n])*

%%

 /* ── 1. Se descartan ──────────────────────────────────────────────────── */
[ \t\r\n\f\v]+                  { /* espacios y saltos de línea */ }
"//"[^\n]*                      { /* comentario de línea */ }
"/*"                            { cmt_line = tok_line; cmt_col = tok_col;
                                  BEGIN(BLOCK_COMMENT); }
<BLOCK_COMMENT>"*/"             { BEGIN(INITIAL); }
<BLOCK_COMMENT>[^*]+            { /* contenido */ }
<BLOCK_COMMENT>"*"              { /* asterisco suelto */ }
<BLOCK_COMMENT><<EOF>>          { printf("Line %d, Column %d: Unterminated block comment: "
                                         "'/*' is never closed with '*/'.\n",
                                         cmt_line, cmt_col);
                                  return 0; }

 /* ── 2. Cadenas ───────────────────────────────────────────────────────── */
\"{STR_BODY}\"                  { EMIT("STRING");  /* sin comillas en el lexema final: ver lexer.py */ }
\"{STR_BODY}\\?                 { ERR("Unterminated string: missing closing '\"' "
                                      "before the end of the line."); }

 /* ── 3. Números mal formados ──────────────────────────────────────────── */
{DIGIT}+(\.{DIGIT}*){2,}        { ERR("Malformed number '%s': a number may contain at most one '.' "
                                      "with digits on both sides.", yytext); }
{DIGIT}+"."/[^0-9]              { ERR("Malformed number '%s': a decimal number needs at least one "
                                      "digit after the '.'.", yytext); }
\.{DIGIT}+                      { ERR("Malformed number '%s': a decimal number needs at least one "
                                      "digit before the '.'.", yytext); }
{DIGIT}+"."{DIGIT}+{LETTER}{W}* { ERR("Malformed number '%s': a number cannot be immediately "
                                      "followed by letters.", yytext); }

 /* ── 4. Números válidos ───────────────────────────────────────────────── */
{FLOAT}                         { EMIT("NUMBER_FLOAT"); }
{INT}                           { EMIT("NUMBER_INT"); }

 /* ── 5. "Palabra" inválida (dígito+letra, o palabra mezclada con ilegales) */
{DIGIT}{W}*{LETTER}{WB}*        { ERR("Invalid identifier '%s': an identifier cannot start with a digit "
                                      "(and/or contains illegal characters).", yytext); }
{B}+{W}{WB}*                    { ERR("Invalid identifier '%s': illegal character(s) "
                                      "(only ASCII letters, digits and '_' are allowed).", yytext); }
{W}+{B}{WB}*                    { ERR("Invalid identifier '%s': illegal character(s) "
                                      "(only ASCII letters, digits and '_' are allowed).", yytext); }

 /* ── 6. Palabras reservadas (antes que ID: en empate de longitud gana la
  *       primera; "cliente_frecuente" es más largo que "cliente" y gana ID) ── */
"cotizacion"|"cliente"|"producto"|"servicio"|"definir"   { EMIT("KEYWORD"); }
"cantidad"|"precio"|"descuento"|"impuesto"               { EMIT("KEYWORD"); }
"si"|"sino"|"mostrar"|"verdadero"|"falso"                { EMIT("KEYWORD"); }

 /* ── 7. Identificadores ───────────────────────────────────────────────── */
{ID}                            { EMIT("IDENTIFIER"); }

 /* ── 8. Operadores y delimitadores ────────────────────────────────────── */
"=="|"!="|"<="|">="|"&&"|"||"   { EMIT("OPERATOR"); }
[+\-*/%=<>!]                    { EMIT("OPERATOR"); }
[;,(){}\[\]]                    { EMIT("DELIMITER"); }

 /* ── 9. Comodín: cualquier otro carácter es un símbolo desconocido ────── */
.                               { ERR("Unknown symbol '%s' detected.", yytext); }

%%

int main(int argc, char **argv) {
    if (argc > 1 && !(yyin = fopen(argv[1], "r"))) { perror(argv[1]); return 2; }
    printf("Token List:\n");
    yylex();
    return 0;
}
