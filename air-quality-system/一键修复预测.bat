@echo off
chcp 65001 >nul
echo.
echo ═══════════════════════════════════════
echo   修复预测功能 - 正在生成预测数据
echo ═══════════════════════════════════════
echo.

docker exec flask-app python /spark-apps/run_prediction.py

if %errorlevel% neq 0 (
    echo.
    echo [错误] 执行失败，请检查：
    echo 1. Docker容器是否正常运行
    echo 2. 数据库中是否有历史数据
    echo.
    pause
    exit /b 1
)

echo.
echo ═══════════════════════════════════════
echo   完成！请刷新预测页面查看数据
echo ═══════════════════════════════════════
echo.
pause
