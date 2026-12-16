# Horas

**¿Trabajas de verdad 40 horas a la semana?** Horas mide el tiempo real de trabajo: pulsas al empezar, al parar (para comer, un café, el baño…) y al volver, y te dice cuánto has trabajado cada día, cada semana, cada mes y cada año.

Funciona en Windows, macOS y Linux, sin conexión a internet. Solo necesita Python 3.10 o posterior; en Windows, el instalador lo pone si falta.

| Hoy | Semana | Año |
|---|---|---|
| ![Hoy](docs/hoy.png) | ![Semana](docs/sem.png) | ![Año](docs/anio.png) |

## Qué hace

- **Empezar, pausar, reanudar y terminar.** Al pausar eliges el motivo; el contador se para hasta que reanudas.
- **Retomar la jornada.** Si terminas y luego vuelves a trabajar ese mismo día, el rato parado cuenta como pausa y el día sigue sumando.
- **Semana de lunes a domingo**, así que los sábados compensan. Muestra el total frente al objetivo (40 h por defecto, se puede cambiar).
- **Mes y año**: media por día, semanas por encima y por debajo del objetivo y una gráfica por semanas.
- **Correcciones**: cualquier día se puede editar. Si un día te olvidas de pulsar «Terminar», se cierra a las 23:59 y te avisa para que pongas la hora real.
- **Seis estilos a elegir** desde la esquina superior derecha: Original, Reloj de fichar, Suizo, Terminal, Brutalista y Esfera. Cada equipo recuerda el suyo.
- **Tus datos son tuyos**: se guardan en un archivo de tu equipo, con una copia de seguridad de cada día. Nada sale a internet.

> **Importante para empresas:** Horas sirve para que cada persona conozca sus horas reales. No es un registro de jornada oficial (art. 34.9 del Estatuto de los Trabajadores): los datos solo están en el equipo de cada persona y se pueden corregir.

## Instalar

Descarga el proyecto (botón verde *Code → Download ZIP*) y descomprímelo. No hace falta ser administrador.

| Sistema | Cómo |
|---|---|
| **Windows** | Doble clic en `instalar-windows.cmd`. Si no tienes Python, se ofrece a instalarlo. |
| **macOS** | Abre Terminal, escribe `sh ` (con un espacio detrás), arrastra a la ventana el archivo `instalar.sh` y pulsa Intro. Si no tienes Python, macOS ofrece instalar sus herramientas; cuando acabe, repite este paso. |
| **Linux** | En una terminal, dentro de la carpeta: `./instalar.sh` |

Al terminar se abre sola. Después la encontrarás en el menú Inicio (Windows), en *Aplicaciones* (macOS) o en el menú de aplicaciones (Linux), y arranca sola al iniciar sesión. Se ve mejor si tienes Google Chrome o Microsoft Edge: así se abre en su propia ventana, con su icono en la barra. Si no, se abre en tu navegador.

Los datos se guardan en cada equipo por separado: si usas varios ordenadores, apunta tus horas siempre en el mismo.

Para **actualizarla**, descarga la versión nueva y vuelve a instalarla: tus datos se conservan.

## Datos y desinstalación

| Sistema | Dónde están tus datos | Cómo desinstalar |
|---|---|---|
| Windows | `%LOCALAPPDATA%\Horas\datos` | `py "%LOCALAPPDATA%\Horas\app\horas.py" desinstalar` |
| macOS | `~/Library/Application Support/Horas/datos` | `python3 ~/Library/Application\ Support/Horas/app/horas.py desinstalar` |
| Linux | `~/.local/share/horas/datos` | `python3 ~/.local/share/horas/app/horas.py desinstalar` |

Al desinstalar se conservan los datos; bórralos a mano si ya no los quieres.

La aplicación funciona como un pequeño servidor que solo atiende a tu propio equipo (`http://localhost:8766`); nadie más puede conectarse a él.

## Desarrollo

No usa librerías externas, solo Python. Para pasar las pruebas hace falta pytest:

```sh
python -m pytest pruebas
```

## Licencia

[MIT](LICENSE): libre y gratuita para cualquier uso, también en empresas.
