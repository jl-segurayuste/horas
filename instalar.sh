#!/bin/sh
# Instala Horas para el usuario actual (Linux con systemd).
set -eu
cd "$(dirname "$0")"
B="$HOME/.local/share/horas"
mkdir -p "$B" "$HOME/.config/systemd/user" "$HOME/.local/share/applications"
chmod 700 "$B"
rm -rf "$B/app" && cp -r app "$B/app"
cat > "$HOME/.config/systemd/user/horas.service" <<U
[Unit]
Description=Horas (registro personal de jornada)
[Service]
ExecStart=/usr/bin/python3 $B/app/horas.py servidor
Restart=always
RestartSec=3
[Install]
WantedBy=default.target
U
cat > "$HOME/.local/share/applications/horas.desktop" <<U
[Desktop Entry]
Type=Application
Name=Horas
Comment=Tiempo real de trabajo: jornada, pausas y resúmenes
Exec=/usr/bin/python3 $B/app/horas.py abrir
Icon=$B/app/logo.png
StartupWMClass=chrome-localhost__-Default
Categories=Office;
U
systemctl --user daemon-reload
systemctl --user enable --now horas.service
systemctl --user restart horas.service
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Instalado. Busca «Horas» en tus aplicaciones."
