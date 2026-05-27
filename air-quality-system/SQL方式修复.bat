@echo off
chcp 65001 >nul
echo.
echo ═══════════════════════════════════════
echo   使用SQL直接插入预测数据
echo ═══════════════════════════════════════
echo.

echo 正在清理旧预测数据...
docker exec mysql mysql -uairuser -pairpass123 --default-character-set=utf8mb4 air_quality -e "DELETE FROM prediction_results;"

echo 正在生成新预测数据...
docker exec -i mysql mysql -uairuser -pairpass123 --default-character-set=utf8mb4 air_quality < 直接插入预测数据.sql

if %errorlevel% neq 0 (
    echo.
    echo [错误] 执行失败
    pause
    exit /b 1
)

echo.
echo ═══════════════════════════════════════
echo   完成！请刷新预测页面查看数据
echo ═══════════════════════════════════════
echo.
pause
