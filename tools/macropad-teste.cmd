@echo off
rem Arranca o Virtual Macro Text Inputer a partir do codigo, com uma configuracao de teste separada
rem (%TEMP%\MacropadTeste). Nao mexe nas macros reais em %APPDATA%\VirtualMacroTextInputer
rem nem no arranque com o Windows. Saia primeiro do programa, se estiver aberto.
rem Usa python.exe (com consola) para os erros ficarem visiveis.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Falta o ambiente .venv. Corra primeiro run-dev.ps1.
  pause
  exit /b 1
)
start "Virtual Macro Text Inputer (teste)" ".venv\Scripts\python.exe" -m macropad --show-config --no-autostart --config-dir "%TEMP%\MacropadTeste"
