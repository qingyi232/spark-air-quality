@echo off
chcp 65001 >nul
title 空气质量监测系统 - 停止服务

echo ==========================================
echo   停止所有服务
echo ==========================================

docker-compose down

echo.
echo 所有服务已停止
pause
