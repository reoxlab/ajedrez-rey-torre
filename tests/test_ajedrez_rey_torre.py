"""Suite de pruebas para ajedrez-rey-torre v1.0.0 (Reox Lab).

Verifica los 10 requisitos de ``SPEC.md`` más la integridad documental:
1. Tablero 20×20, 100 reyes vs 100 torres, 5 filas por ejército, 10 filas centrales vacías.
2. Rey: 1 casilla en cualquier dirección (8 dirs); sin enroque, sin jaque ni jaque mate.
3. Torre: recta (horizontal/vertical), con bloqueo estricto.
4. Movimientos aleatorios legales; captura al caer.
5. Marcador con barra proporcional y contador de movimientos.
6. Partida completa hasta que un ejército llega a 0 (semilla 42).
7. Ganador, marcador final y movimientos medidos reproducibles (sin forzar).
8. Colores: rey rojo carmesí con corona dorada; torre verde oscuro.
9. Vídeo 45,0 s, 1080×1920, 30 fps, con audio real; panel con código completo,
   logo v2, «Simulado con Python» y tarjeta de suscripción solo en los últimos 3 s.
10. Texto de publicación actualizado con los medidos, sin BORRADOR y sin leyenda de crédito.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pytest

from render import (
    FUENTE_SANS_BOLD,
    RUTA_LOGO,
    RUTA_VIDEO,
    _sprite_rey,
    _sprite_torre,
    cargar_logo,
)
from simulacion import (
    FILAS_EJERCITO,
    PIEZAS_POR_EJERCITO,
    REY,
    SEMILLA_DEFECTO,
    TAMANO_TABLERO,
    TORRE,
    VACIO,
    aplicar_movimiento,
    calcular_estado_marcador,
    contar_ejercitos,
    crear_tablero_inicial,
    ejecutar_simulacion,
    movimientos_legales_pieza,
)


BASE = Path(__file__).resolve().parent.parent
RUTA_TEXTO_PUBLICACION_EXT = (
    Path.home() / "workspace/reoxlab/ajedrez-rey-torre-texto-publicacion.md"
)


def _extraer_fotograma_rgb(ruta_video: Path, t_s: float) -> np.ndarray:
    """Extrae un fotograma RGB exacto del MP4 en el instante ``t_s``.

    Parámetros:
        ruta_video: Ruta al archivo MP4 renderizado.
        t_s: Marca temporal en segundos.

    Devuelve:
        Arreglo NumPy ``uint8`` de dimensiones ``(1920, 1080, 3)``.

    Supuestos y límites:
        Requiere ``ffmpeg`` en ``PATH`` y resolución ``1080×1920``.
    """
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{t_s:.3f}",
        "-i",
        str(ruta_video),
        "-frames:v",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    bruto = subprocess.check_output(cmd)
    return np.frombuffer(bruto, dtype=np.uint8).reshape((1920, 1080, 3))


def _correlacion_normalizada_max(imagen: np.ndarray, plantilla: np.ndarray) -> float:
    """Calcula la correlación cruzada normalizada (NCC) máxima por FFT.

    Parámetros:
        imagen: Arreglo 2D en escala de grises donde buscar.
        plantilla: Arreglo 2D de la plantilla a localizar.

    Devuelve:
        Valor máximo de NCC dentro de ``[-1,0, 1,0]``.

    Supuestos y límites:
        Devuelve ``0,0`` si ``plantilla`` supera el tamaño de ``imagen`` o tiene varianza nula.
    """
    img = imagen.astype(np.float64)
    tpl = plantilla.astype(np.float64)
    tpl = tpl - np.mean(tpl)
    norm_tpl = float(np.sqrt(np.sum(tpl**2)))
    if norm_tpl < 1e-9:
        return 0.0

    h, w = img.shape
    th, tw = tpl.shape
    if th > h or tw > w:
        return 0.0

    fh = int(2 ** np.ceil(np.log2(h + th - 1)))
    fw = int(2 ** np.ceil(np.log2(w + tw - 1)))

    cor = np.fft.irfft2(
        np.fft.rfft2(img, (fh, fw)) * np.conj(np.fft.rfft2(tpl, (fh, fw))),
        (fh, fw),
    )
    cor = cor[: h - th + 1, : w - tw + 1]

    pad_img = np.pad(img, ((1, 0), (1, 0)), mode="constant")
    pad_sq = np.pad(img**2, ((1, 0), (1, 0)), mode="constant")
    s1 = np.cumsum(np.cumsum(pad_img, axis=0), axis=1)
    s2 = np.cumsum(np.cumsum(pad_sq, axis=0), axis=1)

    suma = s1[th:, tw:] - s1[:-th, tw:] - s1[th:, :-tw] + s1[:-th, :-tw]
    suma2 = s2[th:, tw:] - s2[:-th, tw:] - s2[th:, :-tw] + s2[:-th, :-tw]
    area = float(th * tw)
    var = np.maximum(suma2 - (suma**2) / area, 1e-6)
    ncc = cor / (np.sqrt(var) * norm_tpl)
    return float(np.max(ncc))


def _plantilla_texto_gris(
    texto: str,
    tamano: int,
    fondo: tuple[int, int, int],
    color: tuple[int, int, int],
) -> np.ndarray:
    """Rasteriza un texto en escala de grises como plantilla para búsqueda por NCC.

    Parámetros:
        texto: Cadena de texto a renderizar.
        tamano: Tamaño de la fuente ``DejaVuSans-Bold`` en píxeles.
        fondo: Color RGB de fondo coincidente con el cartel objetivo.
        color: Color RGB del texto.

    Devuelve:
        Arreglo NumPy 2D ``float64`` en escala de grises.

    Supuestos y límites:
        Añade un pequeño margen alrededor de la caja tipográfica.
    """
    fuente = ImageFont.truetype(FUENTE_SANS_BOLD, tamano)
    dummy = Image.new("RGB", (900, 120), fondo)
    dib_d = ImageDraw.Draw(dummy)
    l, t, r, b = dib_d.textbbox((0, 0), texto, font=fuente)
    w = (r - l) + 16
    h = (b - t) + 16
    img = Image.new("RGB", (w, h), fondo)
    dib = ImageDraw.Draw(img)
    dib.text((8 - l, 8 - t), texto, font=fuente, fill=color)
    return np.asarray(img.convert("L"), dtype=np.float64)


def test_01_tablero_inicial_20x20_y_ejercitos() -> None:
    """Verifica el tamaño 20×20 y la colocación inicial 100 reyes abajo, 100 torres arriba, 10 vacías."""
    tablero = crear_tablero_inicial()
    assert len(tablero) == TAMANO_TABLERO == 20
    assert all(len(fila) == 20 for fila in tablero)

    for fila in range(FILAS_EJERCITO):
        assert all(c == TORRE for c in tablero[fila])
    for fila in range(FILAS_EJERCITO, TAMANO_TABLERO - FILAS_EJERCITO):
        assert all(c == VACIO for c in tablero[fila])
    for fila in range(TAMANO_TABLERO - FILAS_EJERCITO, TAMANO_TABLERO):
        assert all(c == REY for c in tablero[fila])

    reyes, torres = contar_ejercitos(tablero)
    assert reyes == PIEZAS_POR_EJERCITO == 100
    assert torres == PIEZAS_POR_EJERCITO == 100


def test_02_rey_1_casilla_8_direcciones_sin_enroque_ni_jaque() -> None:
    """Verifica que el rey solo mueve 1 casilla en 8 direcciones, sin enroque ni restricción de jaque."""
    tablero = [[VACIO for _ in range(TAMANO_TABLERO)] for _ in range(TAMANO_TABLERO)]
    tablero[10][10] = REY
    # Coloca torres atacando casillas adyacentes: en formato batalla NO hay regla de jaque.
    tablero[8][10] = TORRE
    tablero[9][11] = TORRE

    destinos = {(r, c): cap for r, c, cap in movimientos_legales_pieza(tablero, 10, 10)}
    assert len(destinos) == 8
    esperados = {
        (9, 9): False,
        (9, 10): False,
        (9, 11): True,   # Puede capturar a la torre aunque la casilla esté atacada por otra
        (10, 9): False,
        (10, 11): False,
        (11, 9): False,
        (11, 10): False,
        (11, 11): False,
    }
    assert destinos == esperados
    # Sin enroque (salto horizontal de 2 casillas prohibido).
    assert (10, 12) not in destinos and (10, 8) not in destinos

    # En la partida real todos los movimientos de rey tienen distancia Chebyshev == 1.
    res = ejecutar_simulacion(SEMILLA_DEFECTO)
    for mov in res.historial:
        if mov.bando == REY:
            df = abs(mov.destino[0] - mov.origen[0])
            dc = abs(mov.destino[1] - mov.origen[1])
            assert max(df, dc) == 1


def test_03_torre_recta_con_bloqueo() -> None:
    """Comprueba que la torre solo mueve en línea recta ortogonal y nunca salta sobre piezas."""
    tablero = [[VACIO for _ in range(TAMANO_TABLERO)] for _ in range(TAMANO_TABLERO)]
    tablero[10][10] = TORRE
    tablero[7][10] = TORRE   # Aliada arriba
    tablero[13][10] = REY    # Enemiga abajo
    tablero[10][8] = TORRE   # Aliada izquierda
    tablero[10][14] = REY    # Enemiga derecha

    dest = {(r, c): cap for r, c, cap in movimientos_legales_pieza(tablero, 10, 10)}
    assert (8, 10) in dest and dest[(8, 10)] is False
    assert (7, 10) not in dest and (6, 10) not in dest
    assert (12, 10) in dest and (13, 10) in dest and dest[(13, 10)] is True
    assert (14, 10) not in dest
    assert (10, 9) in dest and (10, 8) not in dest and (10, 7) not in dest
    assert (10, 14) in dest and dest[(10, 14)] is True
    assert (10, 15) not in dest
    # Sin movimientos diagonales.
    assert (9, 9) not in dest and (11, 11) not in dest

    res = ejecutar_simulacion(SEMILLA_DEFECTO)
    for mov in res.historial:
        if mov.bando == TORRE:
            df = abs(mov.destino[0] - mov.origen[0])
            dc = abs(mov.destino[1] - mov.origen[1])
            assert (df == 0) != (dc == 0)


def test_04_movimientos_aleatorios_legales_y_captura_al_caer() -> None:
    """Verifica validación de jugadas legales y eliminación de la pieza enemiga al capturar."""
    tablero = [[VACIO for _ in range(TAMANO_TABLERO)] for _ in range(TAMANO_TABLERO)]
    tablero[10][10] = REY
    tablero[10][11] = TORRE
    tablero[13][10] = TORRE
    tablero[13][15] = REY

    with pytest.raises(ValueError):
        aplicar_movimiento(tablero, (10, 10), (10, 12))  # Salto ilegal del rey

    bando, cap = aplicar_movimiento(tablero, (10, 10), (10, 11))
    assert bando == REY and cap is True
    assert tablero[10][10] == VACIO and tablero[10][11] == REY
    assert contar_ejercitos(tablero) == (2, 1)

    bando2, cap2 = aplicar_movimiento(tablero, (13, 10), (13, 15))
    assert bando2 == TORRE and cap2 is True
    assert tablero[13][10] == VACIO and tablero[13][15] == TORRE
    assert contar_ejercitos(tablero) == (1, 1)


def test_05_marcador_barra_proporcional_y_contador() -> None:
    """Verifica marcador, proporciones de barra y contador en todos los movimientos."""
    res = ejecutar_simulacion(SEMILLA_DEFECTO)
    prev_r, prev_t = 100, 100

    est0 = calcular_estado_marcador(100, 100, 0)
    assert est0.texto_marcador == "Reyes 100 | 100 Torres"
    assert est0.texto_movimientos == "0 movimientos"
    assert est0.proporcion_reyes == pytest.approx(0.5)

    for mov in res.historial:
        if mov.captura:
            if mov.bando == REY:
                assert mov.torres_restantes == prev_t - 1
                assert mov.reyes_restantes == prev_r
            else:
                assert mov.reyes_restantes == prev_r - 1
                assert mov.torres_restantes == prev_t
        else:
            assert mov.reyes_restantes == prev_r
            assert mov.torres_restantes == prev_t

        est = calcular_estado_marcador(mov.reyes_restantes, mov.torres_restantes, mov.numero)
        assert est.texto_marcador == f"Reyes {mov.reyes_restantes} | {mov.torres_restantes} Torres"
        assert est.movimientos == mov.numero
        total = mov.reyes_restantes + mov.torres_restantes
        assert est.proporcion_reyes == pytest.approx(mov.reyes_restantes / float(total))
        assert est.proporcion_reyes + est.proporcion_torres == pytest.approx(1.0)
        prev_r, prev_t = mov.reyes_restantes, mov.torres_restantes


def test_06_partida_completa_hasta_cero_semilla_42() -> None:
    """Comprueba que la batalla con semilla 42 concluye con un ejército en 0 y sobrevivientes."""
    res = ejecutar_simulacion(SEMILLA_DEFECTO)
    assert res.semilla == 42
    assert res.movimientos_totales == len(res.historial) > 0
    assert (res.reyes_final == 0) != (res.torres_final == 0)
    assert res.sobrevivientes == max(res.reyes_final, res.torres_final) > 0
    assert contar_ejercitos(res.tablero_final) == (res.reyes_final, res.torres_final)


def test_07_ganador_marcador_final_y_movimientos_medidos_reproducibles() -> None:
    """Verifica reproducibilidad bit a bit y los valores medidos de la corrida oficial (semilla 42)."""
    ejecutar_simulacion.cache_clear()
    c1 = ejecutar_simulacion(SEMILLA_DEFECTO)
    ejecutar_simulacion.cache_clear()
    c2 = ejecutar_simulacion(SEMILLA_DEFECTO)

    assert c1.ganador == c2.ganador == "Torres"
    assert c1.reyes_final == c2.reyes_final == 0
    assert c1.torres_final == c2.torres_final == 5
    assert c1.sobrevivientes == 5
    assert c1.movimientos_totales == c2.movimientos_totales == 5664
    assert c1.tablero_final == c2.tablero_final
    assert c1.historial == c2.historial
    assert c1.muestras[0] == (100, 100)
    assert c1.muestras[1000] == (70, 77)
    assert c1.muestras[2000] == (45, 52)
    assert c1.muestras[3000] == (14, 29)
    assert c1.muestras[5000] == (1, 9)
    assert c1.muestras[5664] == (0, 5)


def test_08_colores_rey_carmesi_corona_dorada_y_torre_verde_oscuro() -> None:
    """Verifica por píxeles los colores exigidos: rey carmesí/oro y torre verde oscuro."""
    arr_rey = np.asarray(_sprite_rey(), dtype=np.uint8)
    arr_torre = np.asarray(_sprite_torre(), dtype=np.uint8)

    opacos_r = arr_rey[arr_rey[:, :, 3] > 200]
    carmesi = np.sum((opacos_r[:, 0] > 140) & (opacos_r[:, 1] < 55) & (opacos_r[:, 2] < 75))
    corona_oro = np.sum((opacos_r[:, 0] > 210) & (opacos_r[:, 1] > 165) & (opacos_r[:, 2] < 140))
    assert carmesi > 350, f"Faltan píxeles rojo carmesí en sprite del rey ({carmesi})"
    assert corona_oro > 150, f"Faltan píxeles de corona dorada en sprite del rey ({corona_oro})"

    opacos_t = arr_torre[arr_torre[:, :, 3] > 200]
    verde_oscuro = np.sum(
        (opacos_t[:, 1] > opacos_t[:, 0] + 25)
        & (opacos_t[:, 1] > opacos_t[:, 2] + 15)
        & (opacos_t[:, 1] < 130)
    )
    esmeralda_claro = np.sum(
        (opacos_t[:, 1] > opacos_t[:, 0] + 20)
        & (opacos_t[:, 1] >= 130)
    )
    assert verde_oscuro > 300, f"Faltan píxeles verde oscuro en sprite de la torre ({verde_oscuro})"
    assert esmeralda_claro > 250, f"Falta contraste esmeralda en sprite de la torre ({esmeralda_claro})"


def test_09_video_45s_1080x1920_30fps_audio_codigo_logo_y_pie() -> None:
    """Comprueba duración 45,0 s, 1080×1920, 30 fps, audio real, código, logo v2, pie y tarjeta."""
    assert RUTA_VIDEO.exists(), f"No existe el vídeo esperado en {RUTA_VIDEO}"
    assert RUTA_LOGO.exists()

    cmd_probe = [
        "ffprobe",
        "-v",
        "error",
        "-show_format",
        "-show_streams",
        "-of",
        "json",
        str(RUTA_VIDEO),
    ]
    info = json.loads(subprocess.check_output(cmd_probe).decode("utf-8"))
    dur = float(info["format"]["duration"])
    assert 44.9 <= dur <= 45.1

    streams_v = [s for s in info["streams"] if s["codec_type"] == "video"]
    streams_a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    assert len(streams_v) == 1
    assert len(streams_a) == 1

    sv = streams_v[0]
    assert int(sv["width"]) == 1080
    assert int(sv["height"]) == 1920
    num, den = (int(p) for p in sv["r_frame_rate"].split("/"))
    assert num / den == pytest.approx(30.0, abs=0.05)

    cmd_audio = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(RUTA_VIDEO),
        "-vn",
        "-f",
        "s16le",
        "-ac",
        "2",
        "-ar",
        "44100",
        "-",
    ]
    pcm = np.frombuffer(subprocess.check_output(cmd_audio), dtype=np.int16).astype(np.float64)
    rms = float(np.sqrt(np.mean(pcm**2)))
    assert rms > 400.0

    logo_gris = np.asarray(cargar_logo(148).convert("L"), dtype=np.float64)
    pie_tpl = _plantilla_texto_gris(
        "Simulado con Python",
        28,
        fondo=(8, 12, 18),
        color=(203, 213, 225),
    )
    codigo_tpl = _plantilla_texto_gris(
        "simulacion.py",
        24,
        fondo=(19, 29, 54),
        color=(255, 209, 102),
    )
    sub_tpl = _plantilla_texto_gris(
        "Ciencia y tecnología sin humo",
        34,
        fondo=(15, 22, 40),
        color=(255, 255, 255),
    )
    reox_tpl = _plantilla_texto_gris(
        "@reoxlab",
        48,
        fondo=(15, 22, 40),
        color=(255, 209, 102),
    )

    for t_s in (1.0, 11.0, 22.0, 36.0, 44.0):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_s)
        gris = np.asarray(Image.fromarray(frame).convert("L"), dtype=np.float64)

        ncc_logo = _correlacion_normalizada_max(gris[35:215, 35:220], logo_gris)
        ncc_pie = _correlacion_normalizada_max(gris[1830:1910, 315:765], pie_tpl)
        assert ncc_logo > 0.85, f"Logo v2 ausente en t={t_s}s (NCC={ncc_logo:.3f})"
        assert ncc_pie > 0.85, f"«Simulado con Python» ausente en t={t_s}s (NCC={ncc_pie:.3f})"

        if t_s < 10.0:
            ncc_cod = _correlacion_normalizada_max(gris[240:330, 38:520], codigo_tpl)
            assert ncc_cod > 0.85, f"Panel de código ausente en t={t_s}s (NCC={ncc_cod:.3f})"

        zona_sub = gris[1320:1800, 35:1045]
        ncc_sub = _correlacion_normalizada_max(zona_sub, sub_tpl)
        ncc_reox = _correlacion_normalizada_max(zona_sub, reox_tpl)
        if t_s < 42.0:
            assert ncc_sub < 0.65 and ncc_reox < 0.50, f"Tarjeta adelantada en t={t_s}s"
        else:
            assert ncc_sub > 0.90 and ncc_reox > 0.90, f"Falta tarjeta en t={t_s}s"


def test_10_texto_publicacion_actualizado_docstrings_y_sin_credito() -> None:
    """Verifica texto de publicación actualizado sin BORRADOR, X <= 280 chars y sin créditos."""
    for nombre in ("simulacion.py", "audio.py", "render.py"):
        ruta = BASE / nombre
        codigo = ruta.read_text(encoding="utf-8")
        arbol = ast.parse(codigo)
        assert ast.get_docstring(arbol), f"Falta docstring de módulo en {nombre}"
        for nodo in ast.walk(arbol):
            if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                doc = ast.get_docstring(nodo)
                assert doc and len(doc.strip()) >= 10, f"Falta docstring en {nombre}:{nodo.name}"

        for prohibido in ("Inspirado en", "sim.ba.ttle.chess", "DgoAVbjuC6Y", "ChessBattles"):
            assert prohibido not in codigo, f"Cadena prohibida '{prohibido}' encontrada en {nombre}"

    for ruta_pub in (BASE / "texto-publicacion.md", RUTA_TEXTO_PUBLICACION_EXT):
        assert ruta_pub.exists(), f"Falta texto de publicación en {ruta_pub}"
        texto_pub = ruta_pub.read_text(encoding="utf-8")
        assert "BORRADOR" not in texto_pub.upper(), f"Aún dice BORRADOR en {ruta_pub}"
        assert "5 664" in texto_pub
        assert "Torres" in texto_pub
        assert "42" in texto_pub
        for prohibido in ("Inspirado en", "sim.ba.ttle.chess", "DgoAVbjuC6Y", "ChessBattles"):
            assert prohibido not in texto_pub, f"Cadena prohibida '{prohibido}' en {ruta_pub}"

        assert "## X" in texto_pub, f"Falta sección ## X en {ruta_pub}"
        texto_x = texto_pub.split("## X", 1)[1].strip()
        assert 40 <= len(texto_x) <= 280, (
            f"El texto de X mide {len(texto_x)} caracteres (máximo 280) en {ruta_pub}"
        )
