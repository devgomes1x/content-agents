@echo off
REM Renderiza video (modo sem API, sem audio)
REM Uso: renderizar.bat ..\projetos\001-meu-tema
set PROJ=%1
if "%PROJ%"=="" set PROJ=..\projetos\001-meu-tema
python pipeline.py --project %PROJ% --render-video --no-audio
pause
