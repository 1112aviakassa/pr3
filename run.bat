@echo off
color 0a
title ZIYO AVIAKASSA Bot

echo ------------------------------------------
echo ZIYO AVIAKASSA Bot ishga tushirilmoqda...
echo ------------------------------------------

:: Eski jarayonlarni to'xtatamiz
taskkill /F /IM python.exe /T >nul 2>&1
taskkill /F /IM py.exe /T >nul 2>&1

echo Bot ishga tushirilmoqda...
py bot.py

pause
