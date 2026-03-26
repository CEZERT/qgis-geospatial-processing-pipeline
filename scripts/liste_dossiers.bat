@echo off
setlocal
cd /d "%~dp0"
tree . /A > arborescence_dossiers.txt
echo Fichier cree : arborescence_dossiers.txt
pause