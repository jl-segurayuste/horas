# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones según
[SemVer](https://semver.org/lang/es/). Cada versión publicada tiene su etiqueta `vX.Y.Z` y su
release en GitHub, con el ZIP listo para instalar.

## [Sin publicar]

## [1.1.0] — 2026-12-24

### Añadido
- Exportar a CSV desde la vista Año: cada tramo de trabajo, pausa y día libre del año, separado
  por «;» para que Excel o LibreOffice lo abran en columnas. Los textos que empiezan por `=`, `+`,
  `-` o `@` se guardan con un apóstrofo delante para que la hoja de cálculo no los ejecute como fórmula.

### Cambiado
- El CI pasa ruff y prueba la exportación con el servidor en marcha.

### Corregido
- Una hora o fecha con un salto de línea detrás se daba por buena y dejaba el día y el CSV mal
  guardados; ahora se rechaza.
- Una petición con el JSON anidado miles de veces da un error claro en vez de cortar la conexión.

## [1.0.0] — 2026-12-18

Primera versión publicada.

### Añadido
- Empezar, pausar (con motivo), reanudar, terminar y retomar la jornada el mismo día.
- Resúmenes de semana (de lunes a domingo, frente a un objetivo que se puede cambiar), mes y año.
- Vista Día: el día de principio a fin, con la tarea de cada rato y el motivo de cada pausa,
  editables también en días pasados.
- Análisis: puntos de mejora sacados de los datos (bloques sin interrupciones, en qué se van
  las pausas, días y horas que rinden menos, retomadas y evolución).
- Referencias de las pausas por motivo (por vez y al día), como descanso u obligación.
- Objetivo semanal comparado con descansos o en neto.
- Tareas guardadas como botones, sin duplicados por mayúsculas ni tildes.
- Festivos, vacaciones y permisos que rebajan el objetivo de su semana.
- Correcciones de cualquier día; un día que se queda abierto se cierra a las 23:59 y avisa.
- Seis estilos: Original, Reloj de fichar, Suizo, Terminal, Brutalista y Esfera.
- Instalador para Windows, macOS y Linux, con arranque al iniciar sesión y lanzador propio.
- Datos solo en el equipo, con una copia de seguridad diaria (se guardan 60).

### Corregido
- Corregir las horas del día en plena pausa ya no da la jornada por terminada: la pausa sigue
  abierta con su motivo.
- Un motivo de pausa con comillas o `<` ya no rompe su botón.
- Si no se puede guardar (disco lleno, sin permisos), la ventana muestra el motivo en vez de
  quedarse sin respuesta.

[Sin publicar]: https://github.com/jl-segurayuste/horas/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/jl-segurayuste/horas/releases/tag/v1.1.0
[1.0.0]: https://github.com/jl-segurayuste/horas/releases/tag/v1.0.0
