"""Motor de simulación de batalla aleatoria: 100 Reyes vs 100 Torres (20×20).

Modela un tablero cuadriculado de 20×20 casillas en formato batalla, sin
enroque, sin jaque ni jaque mate. Los 100 reyes ocupan las 5 filas inferiores
y las 100 torres las 5 filas superiores, dejando las 10 filas centrales vacías.

Reglas aplicadas:
    - Rey: desplazamiento de exactamente 1 casilla en cualquiera de las 8
      direcciones (ortogonales y diagonales) dentro del tablero. Sin enroque,
      sin jaque ni jaque mate: se captura como cualquier otra pieza.
    - Torre: desplazamiento en línea recta (horizontal o vertical) a cualquier
      distancia dentro del tablero, con bloqueo estricto (no salta sobre otras piezas).
    - Captura al caer: aterrizar sobre una casilla enemiga la elimina del tablero.
    - Orden de juego: alternancia estricta por turno (inician Reyes), eligiendo
      uniformemente al azar entre todos los movimientos legales del bando activo.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import random
from typing import Dict, List, Tuple

import numpy as np


# Dimensiones del tablero y distribución inicial de ambos ejércitos.
TAMANO_TABLERO: int = 20
FILAS_EJERCITO: int = 5
PIEZAS_POR_EJERCITO: int = TAMANO_TABLERO * FILAS_EJERCITO  # 100 piezas por bando

# Códigos enteros de ocupación en la matriz 20×20 (fila 0 arriba, fila 19 abajo).
VACIO: int = 0
REY: int = 1
TORRE: int = 2

# Vectores unitarios de desplazamiento del rey (8 direcciones, 1 paso) y de la torre (ortogonal).
DIRECCIONES_REY: Tuple[Tuple[int, int], ...] = (
    (-1, -1),
    (-1, 0),
    (-1, 1),
    (0, -1),
    (0, 1),
    (1, -1),
    (1, 0),
    (1, 1),
)
DIRECCIONES_TORRE: Tuple[Tuple[int, int], ...] = (
    (-1, 0),
    (1, 0),
    (0, -1),
    (0, 1),
)

# Parámetros reproducibles de la corrida oficial y del vídeo 9:16 (45,0 s).
SEMILLA_DEFECTO: int = 42
MAX_MOVIMIENTOS_DEFECTO: int = 200000
REGLA_ORDEN: str = (
    "Alternancia estricta por turno (inician Reyes); "
    "selección uniforme aleatoria entre todos los movimientos legales del bando."
)

# Fases exactas del SPEC (45,0 s totales a 30 fps):
# 0–10 s código; 10–14 s tablero y reglas; 14–32 s batalla; 32–42 s final y medidos; 42–45 s tarjeta.
DURACION_CODIGO_S: float = 10.0
DURACION_INICIO_S: float = 4.0
DURACION_BATALLA_S: float = 18.0
DURACION_FINAL_S: float = 10.0
DURACION_SUSCRIPCION_S: float = 3.0
DURACION_VIDEO_S: float = (
    DURACION_CODIGO_S
    + DURACION_INICIO_S
    + DURACION_BATALLA_S
    + DURACION_FINAL_S
    + DURACION_SUSCRIPCION_S
)
FPS_VIDEO: int = 30
ANCHO_VIDEO_PX: int = 1080
ALTO_VIDEO_PX: int = 1920


@dataclass(frozen=True)
class MovimientoRegistrado:
    """Registro inmutable de un movimiento ejecutado en la batalla.

    Atributos:
        numero: Índice secuencial del movimiento (1..N).
        bando: Identificador del ejército que mueve (``REY`` o ``TORRE``).
        origen: Coordenada ``(fila, col)`` de partida.
        destino: Coordenada ``(fila, col)`` de llegada.
        captura: ``True`` si el movimiento eliminó una pieza enemiga al caer.
        reyes_restantes: Total de reyes vivos tras este movimiento.
        torres_restantes: Total de torres vivas tras este movimiento.
    """

    numero: int
    bando: int
    origen: Tuple[int, int]
    destino: Tuple[int, int]
    captura: bool
    reyes_restantes: int
    torres_restantes: int


@dataclass(frozen=True)
class EstadoMarcador:
    """Representación del marcador, barra proporcional y contador en pantalla.

    Atributos:
        reyes: Cantidad actual de reyes en el tablero.
        torres: Cantidad actual de torres en el tablero.
        movimientos: Número de movimientos transcurridos.
        texto_marcador: Etiqueta formateada ``'Reyes X | Y Torres'``.
        texto_movimientos: Etiqueta formateada de conteo en español.
        proporcion_reyes: Fracción en ``[0, 1]`` de la barra asignada a reyes.
        proporcion_torres: Fracción en ``[0, 1]`` de la barra asignada a torres.
    """

    reyes: int
    torres: int
    movimientos: int
    texto_marcador: str
    texto_movimientos: str
    proporcion_reyes: float
    proporcion_torres: float


@dataclass(frozen=True)
class ResultadoBatalla:
    """Resultado completo, reproducible y verificado de una corrida de simulación.

    Atributos:
        semilla: Semilla entera del generador pseudoaleatorio utilizada.
        regla_orden: Descripción textual de la regla de turnos aplicada.
        movimientos_totales: Número total de movimientos hasta el fin de la batalla.
        ganador: Nombre del ejército vencedor (``'Reyes'`` o ``'Torres'``).
        reyes_final: Sobrevivientes del bando de reyes al terminar.
        torres_final: Sobrevivientes del bando de torres al terminar.
        sobrevivientes: Cantidad total de piezas vivas del bando ganador.
        historial: Tupla ordenada con todos los ``MovimientoRegistrado``.
        tablero_inicial: Matriz 20×20 inmutable al inicio (movimiento 0).
        tablero_final: Matriz 20×20 inmutable tras el último movimiento.
        muestras: Diccionario ``{num_movimiento: (reyes, torres)}`` en hitos clave.
    """

    semilla: int
    regla_orden: str
    movimientos_totales: int
    ganador: str
    reyes_final: int
    torres_final: int
    sobrevivientes: int
    historial: Tuple[MovimientoRegistrado, ...]
    tablero_inicial: Tuple[Tuple[int, ...], ...]
    tablero_final: Tuple[Tuple[int, ...], ...]
    muestras: Dict[int, Tuple[int, int]]


def crear_tablero_inicial() -> List[List[int]]:
    """Construye la matriz inicial 20×20 con 100 torres arriba y 100 reyes abajo.

    Parámetros:
        Ninguno.

    Devuelve:
        Lista de 20 filas por 20 columnas con valores ``VACIO``, ``REY`` o ``TORRE``.

    Supuestos y límites:
        Las filas ``0..4`` alojan torres, ``5..14`` quedan vacías y ``15..19`` alojan reyes.
    """
    tablero: List[List[int]] = [
        [VACIO for _ in range(TAMANO_TABLERO)] for _ in range(TAMANO_TABLERO)
    ]
    # 5 filas superiores (100 casillas) para las torres.
    for fila in range(FILAS_EJERCITO):
        for col in range(TAMANO_TABLERO):
            tablero[fila][col] = TORRE

    # 5 filas inferiores (100 casillas) para los reyes; las 10 centrales quedan vacías.
    for fila in range(TAMANO_TABLERO - FILAS_EJERCITO, TAMANO_TABLERO):
        for col in range(TAMANO_TABLERO):
            tablero[fila][col] = REY

    return tablero


def contar_ejercitos(tablero: List[List[int]] | Tuple[Tuple[int, ...], ...]) -> Tuple[int, int]:
    """Cuenta el número actual de reyes y torres vivas sobre el tablero.

    Parámetros:
        tablero: Matriz bidimensional ``20×20`` con códigos de ocupación.

    Devuelve:
        Tupla ``(cantidad_reyes, cantidad_torres)``.

    Supuestos y límites:
        Ignora cualquier casilla marcada como ``VACIO``.
    """
    reyes = 0
    torres = 0
    for fila in tablero:
        for celda in fila:
            if celda == REY:
                reyes += 1
            elif celda == TORRE:
                torres += 1
    return reyes, torres


def movimientos_legales_pieza(
    tablero: List[List[int]] | Tuple[Tuple[int, ...], ...],
    fila: int,
    col: int,
) -> List[Tuple[int, int, bool]]:
    """Calcula los movimientos legales de una pieza respetando reglas de batalla.

    Parámetros:
        tablero: Matriz ``20×20`` del estado actual del juego.
        fila: Índice de fila de la pieza en ``[0, 19]``.
        col: Índice de columna de la pieza en ``[0, 19]``.

    Devuelve:
        Lista de tuplas ``(dest_fila, dest_col, es_captura)`` legalmente alcanzables.

    Supuestos y límites:
        Devuelve lista vacía si la casilla está vacía. El rey avanza 1 casilla en
        cualquiera de las 8 direcciones sin regla de jaque ni enroque. La torre se
        desliza en línea recta ortogonal con bloqueo estricto ante piezas aliadas o
        tras capturar una pieza enemiga.
    """
    pieza = tablero[fila][col]
    if pieza == REY:
        destinos_rey: List[Tuple[int, int, bool]] = []
        for df, dc in DIRECCIONES_REY:
            nf = fila + df
            nc = col + dc
            if 0 <= nf < TAMANO_TABLERO and 0 <= nc < TAMANO_TABLERO:
                ocupante = tablero[nf][nc]
                if ocupante == VACIO:
                    destinos_rey.append((nf, nc, False))
                elif ocupante == TORRE:
                    destinos_rey.append((nf, nc, True))
        return destinos_rey

    if pieza == TORRE:
        destinos_torre: List[Tuple[int, int, bool]] = []
        for df, dc in DIRECCIONES_TORRE:
            nf = fila + df
            nc = col + dc
            while 0 <= nf < TAMANO_TABLERO and 0 <= nc < TAMANO_TABLERO:
                ocupante = tablero[nf][nc]
                if ocupante == VACIO:
                    destinos_torre.append((nf, nc, False))
                elif ocupante == REY:
                    # Captura permitida al caer, pero bloquea el avance posterior en la línea.
                    destinos_torre.append((nf, nc, True))
                    break
                else:
                    # Pieza aliada bloquea el paso en esta dirección.
                    break
                nf += df
                nc += dc
        return destinos_torre

    return []


def movimientos_legales_bando(
    tablero: List[List[int]] | Tuple[Tuple[int, ...], ...],
    bando: int,
) -> List[Tuple[int, int, int, int, bool]]:
    """Recopila todos los movimientos legales disponibles para un ejército completo.

    Parámetros:
        tablero: Matriz ``20×20`` del estado actual del juego.
        bando: Identificador del ejército (``REY`` o ``TORRE``).

    Devuelve:
        Lista determinista de tuplas ``(orig_fila, orig_col, dest_fila, dest_col, es_captura)``.

    Supuestos y límites:
        Recorre filas y columnas en orden creciente para garantizar reproducibilidad.
    """
    movimientos: List[Tuple[int, int, int, int, bool]] = []
    for fila in range(TAMANO_TABLERO):
        for col in range(TAMANO_TABLERO):
            if tablero[fila][col] == bando:
                for df, dc, cap in movimientos_legales_pieza(tablero, fila, col):
                    movimientos.append((fila, col, df, dc, cap))
    return movimientos


def aplicar_movimiento(
    tablero: List[List[int]],
    origen: Tuple[int, int],
    destino: Tuple[int, int],
) -> Tuple[int, bool]:
    """Ejecuta un desplazamiento validando legalidad y resolviendo la captura al caer.

    Parámetros:
        tablero: Matriz ``20×20`` mutable sobre la que se aplica la jugada.
        origen: Coordenada ``(fila, col)`` de salida.
        destino: Coordenada ``(fila, col)`` de llegada.

    Devuelve:
        Tupla ``(bando_que_movio, hubo_captura)``.

    Supuestos y límites:
        Lanza ``ValueError`` si en ``origen`` no hay pieza o si ``destino`` no es
        un movimiento legal según las reglas de cada pieza.
    """
    of, oc = origen
    df, dc = destino
    pieza = tablero[of][oc]
    if pieza == VACIO:
        raise ValueError(f"No hay pieza en la casilla de origen {origen}.")

    legales = movimientos_legales_pieza(tablero, of, oc)
    coincidencia = next(((r, c, cap) for r, c, cap in legales if r == df and c == dc), None)
    if coincidencia is None:
        raise ValueError(f"Movimiento ilegal de {origen} a {destino} para pieza {pieza}.")

    _, _, captura = coincidencia
    tablero[of][oc] = VACIO
    tablero[df][dc] = pieza
    return pieza, captura


def calcular_estado_marcador(
    reyes: int,
    torres: int,
    movimientos: int,
) -> EstadoMarcador:
    """Construye los valores del marcador, barra proporcional y contador en pantalla.

    Parámetros:
        reyes: Número de reyes vivos.
        torres: Número de torres vivas.
        movimientos: Contador acumulado de movimientos ejecutados.

    Devuelve:
        Instancia ``EstadoMarcador`` con proporciones normalizadas y textos formateados.

    Supuestos y límites:
        Si ambos contadores fueran cero, asigna ``0,5`` a cada lado por seguridad.
    """
    total = reyes + torres
    if total <= 0:
        prop_r, prop_t = 0.5, 0.5
    else:
        prop_r = reyes / float(total)
        prop_t = torres / float(total)

    txt_mov = f"{movimientos:,}".replace(",", " ")
    palabra = "movimiento" if movimientos == 1 else "movimientos"
    return EstadoMarcador(
        reyes=reyes,
        torres=torres,
        movimientos=movimientos,
        texto_marcador=f"Reyes {reyes} | {torres} Torres",
        texto_movimientos=f"{txt_mov} {palabra}",
        proporcion_reyes=prop_r,
        proporcion_torres=prop_t,
    )


@lru_cache(maxsize=8)
def ejecutar_simulacion(
    semilla: int = SEMILLA_DEFECTO,
    max_movimientos: int = MAX_MOVIMIENTOS_DEFECTO,
) -> ResultadoBatalla:
    """Ejecuta una batalla completa desde 100 vs 100 hasta extinguir un ejército.

    Parámetros:
        semilla: Semilla entera fija para el generador ``random.Random``.
        max_movimientos: Límite de seguridad de jugadas antes de abortar bucles.

    Devuelve:
        Objeto ``ResultadoBatalla`` con todo el historial de movimientos y mediciones.

    Supuestos y límites:
        Si un bando queda momentáneamente sin movimientos legales (ahogo parcial),
        cede el turno al otro bando. Si ninguno tiene movimientos o se supera
        ``max_movimientos``, lanza ``RuntimeError``.
    """
    rng = random.Random(semilla)
    tablero = crear_tablero_inicial()
    tablero_inicial = tuple(tuple(fila) for fila in tablero)

    reyes = PIEZAS_POR_EJERCITO
    torres = PIEZAS_POR_EJERCITO
    turno = REY
    movimientos = 0
    historial: List[MovimientoRegistrado] = []
    muestras: Dict[int, Tuple[int, int]] = {0: (reyes, torres)}
    hitos_interes = (20, 60, 120, 250, 500, 1000, 2000, 3000, 5000, 8000, 12000)

    while reyes > 0 and torres > 0:
        if movimientos >= max_movimientos:
            raise RuntimeError(
                f"La simulación superó el límite de {max_movimientos} movimientos "
                f"(Reyes={reyes}, Torres={torres})."
            )

        legales = movimientos_legales_bando(tablero, turno)
        if not legales:
            # Cede el turno si todas las piezas vivas del bando están bloqueadas.
            otro = TORRE if turno == REY else REY
            if not movimientos_legales_bando(tablero, otro):
                raise RuntimeError("Ambos ejércitos quedaron sin movimientos legales.")
            turno = otro
            continue

        of, oc, df, dc, _ = rng.choice(legales)
        bando_mov, captura = aplicar_movimiento(tablero, (of, oc), (df, dc))
        if captura:
            if bando_mov == REY:
                torres -= 1
            else:
                reyes -= 1

        movimientos += 1
        historial.append(
            MovimientoRegistrado(
                numero=movimientos,
                bando=bando_mov,
                origen=(of, oc),
                destino=(df, dc),
                captura=captura,
                reyes_restantes=reyes,
                torres_restantes=torres,
            )
        )
        if movimientos in hitos_interes:
            muestras[movimientos] = (reyes, torres)

        turno = TORRE if turno == REY else REY

    muestras[movimientos] = (reyes, torres)
    ganador = "Reyes" if reyes > 0 else "Torres"
    sobrevivientes = reyes if reyes > 0 else torres
    tablero_final = tuple(tuple(fila) for fila in tablero)

    return ResultadoBatalla(
        semilla=semilla,
        regla_orden=REGLA_ORDEN,
        movimientos_totales=movimientos,
        ganador=ganador,
        reyes_final=reyes,
        torres_final=torres,
        sobrevivientes=sobrevivientes,
        historial=tuple(historial),
        tablero_inicial=tablero_inicial,
        tablero_final=tablero_final,
        muestras=muestras,
    )


def generar_instantaneas(resultado: ResultadoBatalla) -> np.ndarray:
    """Reconstruye un arreglo ``(N+1, 20, 20)`` con el tablero tras cada movimiento.

    Parámetros:
        resultado: Objeto ``ResultadoBatalla`` devuelto por ``ejecutar_simulacion``.

    Devuelve:
        Arreglo NumPy ``uint8`` de forma ``(movimientos_totales + 1, 20, 20)``.

    Supuestos y límites:
        El índice ``0`` corresponde al tablero inicial y el índice ``k`` al estado
        inmediatamente posterior al movimiento ``k``.
    """
    total = resultado.movimientos_totales
    estados = np.zeros((total + 1, TAMANO_TABLERO, TAMANO_TABLERO), dtype=np.uint8)
    actual = np.array(resultado.tablero_inicial, dtype=np.uint8)
    estados[0] = actual

    for idx, mov in enumerate(resultado.historial, start=1):
        actual = actual.copy()
        actual[mov.origen[0], mov.origen[1]] = VACIO
        actual[mov.destino[0], mov.destino[1]] = mov.bando
        estados[idx] = actual

    return estados


if __name__ == "__main__":
    res = ejecutar_simulacion(SEMILLA_DEFECTO)
    print(f"Semilla: {res.semilla} | Ganador: {res.ganador}")
    print(f"Marcador final: Reyes {res.reyes_final} | {res.torres_final} Torres")
    print(f"Movimientos totales: {res.movimientos_totales}")
    for hito, (cr, ct) in sorted(res.muestras.items()):
        print(f"  Muestra mov {hito:5d}: Reyes {cr:3d} | {ct:3d} Torres")
