# Contribuir

## Cómo está hecha

- `app/horas.py`: el servidor local (solo atiende a `localhost`), los datos y el instalador.
  Solo usa la biblioteca estándar de Python 3.10 o posterior.
- `app/index.html`: toda la interfaz, en un único fichero sin dependencias externas.
- `pruebas/`: pruebas con pytest de la lógica y del servidor.

Los datos viven en un único `horas.json` por equipo. Un cambio no puede romper los datos que ya
tiene la gente: si cambia el formato, `leer()` tiene que seguir entendiendo el anterior.

## Antes de mandar un PR

```sh
python -m pip install pytest
python -m pytest pruebas
```

- Cada fallo corregido o función nueva lleva su prueba.
- Cualquier texto de la persona (tareas, motivos, notas) que se pinte en `index.html` pasa por
  `esc()`.
- Las capturas de `docs/` usan datos inventados, nunca reales.

## Avisar de un fallo

Basta con el sistema, la versión de Python y los pasos para que ocurra. Si hace falta el
`horas.json`, quita antes lo que no quieras compartir.
