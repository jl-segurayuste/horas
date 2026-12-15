# Horas

Registro personal del tiempo real de trabajo: empezar, pausar (con motivo), reanudar, terminar y retomar el mismo día.
Resúmenes por semana (lunes a domingo, sábados incluidos), mes y año frente a un objetivo semanal (40 h por defecto).

- Instalar en Linux: `./instalar.sh` (servicio de usuario `horas.service` en `http://localhost:8766` y lanzador «Horas»).
- Datos: `~/.local/share/horas/datos/horas.json`, con una copia diaria en `copias/` (se guardan 60).
- Si un día se queda sin pulsar «Terminar», se cierra a las 23:59 y la pantalla avisa para corregirlo.
- Pruebas: `pytest pruebas`.
