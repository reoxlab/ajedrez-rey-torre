# 100 Reyes vs 100 Torres en tablero 20×20

¿Cuántos movimientos resiste un ejército de **100 reyes** frente a **100 torres** moviéndose completamente al azar?

El rey solo puede avanzar 1 casilla por turno en cualquiera de las 8 direcciones, mientras que la torre barre filas y columnas enteras sin dejar casillas fuera de alcance. Sin enroque, sin jaque ni jaque mate: el rey se captura como cualquier otra pieza.

Reglas de la simulación en Python:
- Tablero de 20×20 casillas con 100 reyes abajo, 100 torres arriba y 10 filas centrales vacías.
- Rey: 1 casilla en cualquiera de las 8 direcciones; sin enroque, sin jaque ni jaque mate.
- Torre: desplazamiento ortogonal (horizontal/vertical) con bloqueo estricto (no salta sobre otras piezas).
- Captura al caer en casilla enemiga; turnos alternos con elección uniforme entre movimientos legales (semilla fija `42`).

Números medidos de esta corrida oficial:
- **0 mov**: Reyes 100 | 100 Torres
- **1 000 mov**: Reyes 70 | 77 Torres
- **2 000 mov**: Reyes 45 | 52 Torres
- **3 000 mov**: Reyes 14 | 29 Torres
- **5 000 mov**: Reyes 1 | 9 Torres
- **Desenlace real (5 664 movimientos)**: **¡Ganan las Torres!** (`Reyes 0 | 5 Torres`, 5 sobrevivientes)

Simulado con Python. Audio propio CC0 1.0.

Ciencia y tecnología sin humo · @reoxlab

#ReoxLab #Python #Simulacion #Ajedrez #MonteCarlo #CienciaSinHumo

## X

100 reyes (1 casilla, sin jaque) vs 100 torres (línea recta con bloqueo) en tablero 20×20 al azar. A los 3 000 movs ya caían 14|29 bajo el alcance de las torres. Semilla 42: ¡ganan Torres 0|5 en 5 664 movimientos! Simulado con Python. #ReoxLab
