@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
title Capsula - Chave da Matriz
set PY=python
where python >nul 2>nul || set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo Python nao foi encontrado neste computador. Instale em https://www.python.org/downloads/ e abra de novo.
  pause
  exit /b
)
%PY% -c "import numpy" >nul 2>nul
if errorlevel 1 (
  echo Instalando o numpy, so na primeira vez...
  %PY% -m pip install numpy
)
%PY% "%~dp0capsula_menu.py"
pause
