#!/bin/sh
# Instala Horas en Linux o macOS para el usuario actual. No necesita permisos de administrador.
set -eu
cd "$(dirname "$0")"
for p in python3 python; do
    if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
        exec "$p" app/horas.py instalar "$@"
    fi
done
if [ "$(uname)" = Darwin ]; then
    echo "Hace falta Python 3. Se abrirá el instalador de las herramientas de Apple; cuando termine, vuelve a ejecutar este instalador."
    xcode-select --install 2>/dev/null || true
else
    echo "Hace falta Python 3.10 o posterior (por ejemplo: sudo apt install python3)."
fi
exit 1
