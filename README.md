# Horas

**¿Trabajas de verdad 40 horas a la semana?** Horas mide el tiempo real de trabajo: pulsas al empezar, al parar (para comer, un café, el baño…) y al volver, y te dice cuánto has trabajado cada día, cada semana, cada mes y cada año.

*A tiny local time tracker that tells you how many real hours you work per week (UI in Spanish). Runs on Linux, Windows and macOS, needs only Python 3.10+ and no internet connection.*

| Hoy | Semana | Año |
|---|---|---|
| ![Hoy](docs/hoy.png) | ![Semana](docs/sem.png) | ![Año](docs/anio.png) |

## Qué hace

- **Empezar, pausar, reanudar y terminar.** Al pausar eliges el motivo; el contador se para hasta que reanudas.
- **Retomar la jornada.** Si terminas y luego vuelves a trabajar ese mismo día, el rato parado cuenta como pausa y el día sigue sumando.
- **Semana de lunes a domingo**, así que los sábados compensan. Muestra el total frente al objetivo (40 h por defecto, se puede cambiar).
- **Mes y año**: media por día, semanas por encima y por debajo del objetivo y una gráfica por semanas.
- **Correcciones**: cualquier día se puede editar. Si un día te olvidas de pulsar «Terminar», se cierra a las 23:59 y te avisa para que pongas la hora real.
- **Tus datos son tuyos**: un archivo JSON en tu equipo, con una copia diaria. Nada sale a internet.

> **Importante para empresas:** Horas sirve para que cada persona conozca sus horas reales. No es un registro de jornada oficial (art. 34.9 del Estatuto de los Trabajadores): los datos solo están en el equipo de cada persona y se pueden corregir.

## Instalar

Descarga el proyecto (botón *Code → Download ZIP*) y descomprímelo. No hace falta ser administrador.

| Sistema | Cómo |
|---|---|
| **Windows** | Doble clic en `instalar-windows.cmd`. Si no tienes Python, se ofrece a instalarlo. |
| **macOS** | En Terminal: `sh instalar.sh`. Si no tienes Python, macOS ofrece instalarlo. |
| **Linux** | `./instalar.sh` |

Se abre sola al terminar y se queda en el menú Inicio, en *Aplicaciones* o en el menú de aplicaciones. Se ve mejor con Google Chrome o Microsoft Edge instalados (ventana propia, con su icono en la barra); sin ellos se abre en el navegador normal.

El servidor local arranca solo al iniciar sesión y solo escucha en tu equipo (`http://localhost:8766`).

| | Datos | Desinstalar |
|---|---|---|
| Windows | `%LOCALAPPDATA%\Horas\datos` | `py "%LOCALAPPDATA%\Horas\app\horas.py" desinstalar` |
| macOS | `~/Library/Application Support/Horas/datos` | `python3 ~/Library/Application\ Support/Horas/app/horas.py desinstalar` |
| Linux | `~/.local/share/horas/datos` | `python3 ~/.local/share/horas/app/horas.py desinstalar` |

Al desinstalar se conservan los datos.

## Desarrollo

Sin dependencias: solo la biblioteca estándar de Python. Las pruebas usan pytest:

```sh
python -m pytest pruebas
```

## Licencia

[MIT](LICENSE): libre y gratuita para cualquier uso, también en empresas.
