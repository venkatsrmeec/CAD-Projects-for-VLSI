@echo off
cd /d "%~dp0"
set PATH=%~dp0oss-cad-suite-windows-x64-20261209\oss-cad-suite\bin;%~dp0oss-cad-suite-windows-x64-20261209\oss-cad-suite\lib;%PATH%
set PYTHONPATH=src
.\.venv\Scripts\python.exe -m cdc_lite_graph.gui
