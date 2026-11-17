@echo off
setlocal
set "BL=%~1"
if "%BL%"=="" set "BL=C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
if not exist "%BL%" (
  echo Blender nicht gefunden: %BL%
  echo Aufruf: install.cmd "Pfad\zu\blender.exe"
  exit /b 1
)
"%BL%" --background --python "%~dp0install.py"
exit /b %errorlevel%
