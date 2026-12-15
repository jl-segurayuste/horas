@echo off
rem Doble clic para instalar Horas. No necesita permisos de administrador.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar-windows.ps1" %*
pause
