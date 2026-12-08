# SPEC — ajedrez-rey-torre (100 reyes vs 100 torres)

## Fuente (solo interna, NO en vídeo ni texto de publicación)
- Serie ajedrez Reox Lab, mismo formato que los 6 vídeos
  anteriores (alfiles-torres, alfiles-caballos, caballos-torres,
  alfiles-damas, caballos-damas, torres-damas). Fuente original
  de la serie: ChessBattles, IG `DgoAVbjuC6Y`, 2026-12-06.
  El rey NO aparece en el reel original: es una extensión
  pedida por Francisco el 2026-12-07 18:18 («saca otros de
  reyes contra las otras piezas»), para completar TODAS las
  parejas entre las 5 piezas (rey, dama, torre, alfil,
  caballo): C(5,2) = 10 vídeos; los 6 existentes + estos 4.

## Qué se construye
Batalla Reox Lab en Magi con Python, mismo motor que la serie:
tablero 20×20, 100 reyes contra 100 torres, cinco filas por
ejército, diez filas centrales vacías, movimientos aleatorios
legales, captura al caer en la casilla, marcador permanente
con barra proporcional y contador de movimientos. Sin forzar
el resultado: se juega la partida que salga con la semilla 42
(misma semilla que los 4 vídeos verificados de la serie).

- **Rey**: 1 casilla en cualquier dirección (8 direcciones).
  Sin enroque, sin jaque ni jaque mate: el rey se captura como
  cualquier pieza (formato batalla, no partida de ajedrez).
  Color: rojo carmesí con corona dorada.
- **Torre**: recta (horizontal/vertical), con bloqueo (no salta
  por encima de otras piezas). Color: verde oscuro (igual que
  en la serie).
- El rey es lento (1 casilla por turno) y la torre barre filas
  y columnas enteras: medir cuántos movimientos dura la
  partida y quién gana. No forzar el desenlace.
- Sin narración genérica. Audio propio CC0 1.0 documentado.
- Todo en español y unidades métricas (no aplica).
- Sin leyenda de crédito al autor original en vídeo ni texto.
  La fuente queda solo en este SPEC y en el README interno.

## Vídeo
- 45,0 s, 1080×1920, 30 fps, H.264 + AAC.
- Panel con el código Python COMPLETO al inicio
  (`simulacion.py`), con desplazamiento por el archivo real.
- Logo v2 circuito dorado visible en la cabecera.
- «Simulado con Python» abajo.
- Tarjeta de suscripción solo al final («Ciencia y tecnología
  sin humo» + @reoxlab).
- Fases: 0–10 s código; 10–14 s el tablero y las reglas;
  14–32 s la batalla con el marcador en vivo; 32–42 s el
  final y los medidos; 42–45 s tarjeta.

## Máquina y cola
- Magi, Python. **Construye agy** (modelo Hydrogen High,
  cuenta rixuko; en reoxforlife SOLO Claude, nunca GPT).
- Lanzador: `~/workspace/ajedrez-rey-torre-agy-launch.sh`
  (puerta: carga < 4, ningún agy corriendo, y vídeo anterior
  existente; espera máxima 6 h).
- Posición en cola Magi: 25.ª, detrás de ajedrez-rey-caballo.
  El build espera el vídeo de `ajedrez-rey-caballo`.
- Repos: Gitea privado `fpena/ajedrez-rey-torre`, rama `dev`;
  GitHub público `reoxlab/ajedrez-rey-torre`. Espejo tras verificar.

## Publicación
- **Dom 28 feb 2027 17:00 CST**, cinco redes: Facebook,
  Instagram, Threads, YouTube y X. Día único del ajedrez:
  los 10 vídeos salen ese día (09:00–18:00), por orden de
  Francisco 2026-12-07 18:18.
- Programar FB/YT/X el dom 31 ene 2027 21:00.
- Texto de publicación:
  `~/workspace/reoxlab/ajedrez-rey-torre-texto-publicacion.md`
  (BORRADOR hasta medir).
- X: texto corto de 280 caracteres como máximo (el texto
  completo no cabe); publicar por navegador del dispositivo,
  la nube da 403.

## Tests (10)
1. Tablero 20×20, 100 reyes vs 100 torres, 5 filas por
   ejército, 10 filas centrales vacías.
2. Rey: 1 casilla en cualquier dirección; sin enroque, sin
   jaque ni jaque mate (se captura como cualquier pieza).
3. Torre: recta, con bloqueo.
4. Movimientos aleatorios legales; captura al caer.
5. Marcador con barra proporcional y contador de movimientos.
6. Partida completa hasta que un ejército llega a 0 (semilla 42).
7. Ganador, marcador final y movimientos medidos (sin forzar).
8. Colores: rey rojo carmesí con corona dorada; torre verde
   oscuro.
9. Vídeo 45,0 s, 1080×1920, 30 fps, con audio real; panel con
   código completo, logo v2 y «Simulado con Python» visibles
   en fotogramas leídos.
10. Texto de publicación actualizado con los medidos, sin
    BORRADOR y sin leyenda de crédito.
