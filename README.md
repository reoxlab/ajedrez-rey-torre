# 100 Reyes vs 100 Torres (v1.0.0)

Entrega de la serie de ajedrez de Reox Lab: simulación aleatoria de **100 reyes contra 100 torres** en un tablero de **20×20 casillas** (formato batalla: sin enroque, sin jaque ni jaque mate), renderizada en vídeo vertical **9:16 (1080×1920, 30 fps, 45,0 s)** con música instrumental propia bajo **CC0 1.0**.

## Reglas de la simulación

- **Posición inicial**: 100 reyes (rojo carmesí con corona dorada) en las 5 filas inferiores (`15..19`) y 100 torres (verde oscuro) en las 5 filas superiores (`0..4`), con las 10 filas centrales (`5..14`) vacías.
- **Rey**: desplazamiento de 1 casilla en cualquiera de las 8 direcciones (ortogonales y diagonales). Sin enroque, sin jaque ni jaque mate: el rey se captura como cualquier otra pieza.
- **Torre**: desplazamiento recto (horizontal o vertical) a cualquier distancia dentro del tablero, con **bloqueo estricto** (no salta sobre ninguna pieza aliada ni enemiga).
- **Captura al caer**: aterrizar sobre una casilla enemiga la elimina del tablero.
- **Regla de orden**: alternancia estricta por turno (inician Reyes), eligiendo uniformemente al azar entre todos los movimientos legales del bando activo (`random.Random(42)`). Si un bando queda momentáneamente sin movimientos legales, cede el turno.

## Números medidos (corrida oficial, semilla `42`)

| Magnitud | Valor medido |
|---|---:|
| Tablero | 20 × 20 casillas |
| Piezas iniciales | 100 reyes \| 100 torres |
| Ganador | **Torres** |
| Marcador final | **Reyes 0 \| 5 Torres** |
| Sobrevivientes | 5 torres |
| Movimientos totales | **5 664** |
| Muestra mov 0 | Reyes 100 \| 100 Torres |
| Muestra mov 20 | Reyes 98 \| 100 Torres |
| Muestra mov 60 | Reyes 98 \| 98 Torres |
| Muestra mov 120 | Reyes 94 \| 96 Torres |
| Muestra mov 250 | Reyes 90 \| 94 Torres |
| Muestra mov 500 | Reyes 84 \| 89 Torres |
| Muestra mov 1 000 | Reyes 70 \| 77 Torres |
| Muestra mov 2 000 | Reyes 45 \| 52 Torres |
| Muestra mov 3 000 | Reyes 14 \| 29 Torres |
| Muestra mov 5 000 | Reyes 1 \| 9 Torres |
| Muestra mov 5 664 | Reyes 0 \| 5 Torres |

## Reproducción

Requiere Python 3, FFmpeg con `libx264` y `aac`, y las fuentes DejaVu (`DejaVuSans`, `DejaVuSans-Bold` y `DejaVuSansMono`) en `/usr/share/fonts/truetype/dejavu/`.

```sh
python3 -m pip install -r requirements.txt
python3 simulacion.py
python3 render.py
python3 -m pytest -v
```

El vídeo final se genera en `video/ajedrez-rey-torre-9x16-v100.mp4`. La pista de audio se sintetiza algorítmicamente en `audio.py` y se dedica al dominio público bajo CC0 1.0 Universal.

## Referencias internas

- Formato de origen de la serie: «Chess Armies» de ChessBattles ([Instagram `DgoAVbjuC6Y`](https://www.instagram.com/reel/DgoAVbjuC6Y/)), extendido para incluir el rey contra las demás piezas (`C(5,2) = 10` parejas).
