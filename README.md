# Horas

**¿Dónde se te va el tiempo de trabajo?** Horas sirve para mejorar tu propio rendimiento, no solo para contar horas. Pulsas al empezar, al parar (para comer, un café, el baño…) y al volver. Con eso te dice cuánto has trabajado cada día, semana, mes y año, y te ayuda a encontrar dónde se pierde la productividad: pausas que se acumulan, bloques de trabajo demasiado cortos o días que cunden menos.

Funciona en Windows, macOS y Linux, sin conexión a internet. Solo necesita Python 3.10 o posterior; en Windows, el instalador lo pone si falta.

| Hoy | Semana | Año |
|---|---|---|
| ![Hoy](docs/hoy.png) | ![Semana](docs/sem.png) | ![Año](docs/anio.png) |

### Día

![Día: franja de principio a fin, momento a momento, en qué trabajaste y por qué paraste](docs/dia.png)

### Análisis

![Análisis: puntos de mejora, bloques de trabajo, en qué se va el trabajo y pausas frente a su referencia](docs/analisis.png)

### Estilos

| Original | Reloj de fichar | Suizo |
|---|---|---|
| ![Original](docs/estilos/original.png) | ![Reloj de fichar](docs/estilos/fichar.png) | ![Suizo](docs/estilos/suizo.png) |
| **Terminal** | **Brutalista** | **Esfera** |
| ![Terminal](docs/estilos/terminal.png) | ![Brutalista](docs/estilos/bruto.png) | ![Esfera](docs/estilos/esfera.png) |

Las capturas usan datos inventados.

## Qué hace

- **Empezar, pausar, reanudar y terminar.** Al pausar eliges el motivo; el contador se para hasta que reanudas.
- **Retomar la jornada.** Si terminas y luego vuelves a trabajar ese mismo día, el rato parado cuenta como pausa y el día sigue sumando.
- **Semana de lunes a domingo**, así que los sábados compensan. Muestra el total frente al objetivo (40 h por defecto, se puede cambiar).
- **Mes y año**: media por día, semanas por encima y por debajo del objetivo y una gráfica por semanas.
- **Análisis**: puntos de mejora sacados de tus datos (últimas 4 o 12 semanas, o el año): cuánto tiempo trabajas en bloques largos sin interrupciones, en qué se van las pausas, qué día de la semana rindes menos, a qué horas trabajas más, cuántas veces retomas la jornada, si después de un día muy largo el siguiente cunde menos y cómo evoluciona todo eso.
- **Motivo libre**: al pausar con «Otro» puedes escribir qué es (una llamada, un recado…), y aparece así en el análisis.
- **En qué trabajas**: mientras trabajas escribes en qué estás; «Cambiar de tarea» empieza otra desde ese momento sin contar pausa. Al reanudar sigues con la misma salvo que escribas otra.
- **Festivos, vacaciones y permisos**: se marcan desde la vista Día o por rangos en Año. Cada día libre de lunes a viernes rebaja el objetivo de su semana (con 40 h, 8 h por día), así una semana con un festivo se compara con 32 h y no sale «−8 h». Si se trabaja un día libre, las horas suman igual.
- **Tareas guardadas**: cada tarea nueva se guarda sola y sale como botón para elegirla con un clic; si se escribe otra vez con distintas mayúsculas o sin tilde, se usa el nombre guardado. La lista se revisa en Análisis.
- **Vista Día**: el día momento a momento, con una franja de principio a fin (trabajo por tarea y pausas por motivo), en qué se fue el trabajo y por qué paraste. Con ✎ anotas o corriges la tarea de cualquier rato o el motivo de cualquier pausa, también de días pasados.
- **Referencias de las pausas**: minutos razonables por motivo (por vez y al día), marcando cada uno como descanso u obligación. Vienen con unos valores de partida (baño unos 5 min por vez y 20 al día; café y desayuno 15 y 20; comida hasta 60; pausas cortas unos 60 min al día; no más de 2 h seguidas sin parar) y se cambian en Análisis. La vista Día y el análisis avisan cuando algo se pasa, y también cuando se trabaja demasiado sin parar. Son una guía, no una norma: las obligaciones (guardería, recados) no se juzgan, solo se mira que no crezcan.
- **Con descansos o neto**: el objetivo semanal se compara, por defecto, con lo trabajado más los descansos hasta su referencia (baño, café, desayuno; nunca la comida ni las obligaciones), que es como cuenta una jornada una empresa. La cifra neta, solo lo trabajado, se ve siempre al lado y es la que usa el análisis. Se cambia en Año, junto al objetivo.
- **Semana con franjas**: cada día de la semana se ve como una franja; al pasar el ratón dice qué fue cada rato, y al pulsar el día se abre entero. El análisis suma también **en qué se va el trabajo** por tarea.
- **Correcciones**: cualquier día se puede editar. Si un día te olvidas de pulsar «Terminar», se cierra a las 23:59 y te avisa para que pongas la hora real.
- **Seis estilos a elegir** desde la esquina superior derecha: Original, Reloj de fichar, Suizo, Terminal, Brutalista y Esfera. Cada equipo recuerda el suyo.
- **Tus datos son tuyos**: se guardan en un archivo de tu equipo, con una copia de seguridad de cada día. Nada sale a internet.
- **Exportar a CSV**: desde la vista Año, cada tramo, pausa y día libre del año en un fichero que abre cualquier hoja de cálculo.

> **Importante para empresas:** Horas sirve para que cada persona conozca sus horas reales y mejore por sí misma; no está pensada para controlar a nadie. No es un registro de jornada oficial (art. 34.9 del Estatuto de los Trabajadores): los datos solo están en el equipo de cada persona y se pueden corregir.

## Instalar

Descarga la [última versión](https://github.com/jl-segurayuste/horas/releases/latest) (*Source code (zip)*) y descomprímela. No hace falta ser administrador.

| Sistema | Cómo |
|---|---|
| **Windows** | Doble clic en `instalar-windows.cmd`. Si no tienes Python, se ofrece a instalarlo. |
| **macOS** | Abre Terminal, escribe `sh ` (con un espacio detrás), arrastra a la ventana el archivo `instalar.sh` y pulsa Intro. Si no tienes Python, macOS ofrece instalar sus herramientas; cuando acabe, repite este paso. |
| **Linux** | En una terminal, dentro de la carpeta: `./instalar.sh` |

Al terminar se abre sola. Después la encontrarás en el menú Inicio (Windows), en *Aplicaciones* (macOS) o en el menú de aplicaciones (Linux), y arranca sola al iniciar sesión. Se ve mejor si tienes Google Chrome o Microsoft Edge: así se abre en su propia ventana, con su icono en la barra. Si no, se abre en tu navegador.

Los datos se guardan en cada equipo por separado: si usas varios ordenadores, apunta tus horas siempre en el mismo.

Para **actualizarla**, descarga la versión nueva y vuelve a instalarla: tus datos se conservan. Los cambios de cada versión están en el [CHANGELOG](CHANGELOG.md).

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
