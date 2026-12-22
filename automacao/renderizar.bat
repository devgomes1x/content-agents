@echo off
REM Renderiza video (modo sem API, sem audio)
REM Uso: renderizar.bat ..\projetos\002-calendario-beneficios-inss-2027
set PROJ=%1
if "%PROJ%"=="" set PROJ=..\projetos\002-calendario-beneficios-inss-2027
python pipeline.py --project %PROJ% --render-video --no-audio
pause
