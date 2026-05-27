@echo off
chcp 65001 >nul
echo.
echo 测试预测功能...
echo.

REM 测试数据库连接
echo [1/3] 测试数据库连接...
docker exec mysql mysql -uairuser -pairpass123 -e "SELECT COUNT(*) as station_count FROM air_quality.monitoring_stations WHERE status='active';" 2>nul
if errorlevel 1 (
    echo [✗] 数据库连接失败
    pause
    exit /b 1
)
echo [✓] 数据库连接成功
echo.

REM 检查历史数据
echo [2/3] 检查历史数据...
docker exec mysql mysql -uairuser -pairpass123 -e "SELECT COUNT(*) as data_count FROM air_quality.realtime_air_quality;" 2>nul
echo.

REM 检查预测数据
echo [3/3] 检查预测数据...
docker exec mysql mysql -uairuser -pairpass123 -e "SELECT COUNT(*) as prediction_count FROM air_quality.prediction_results;" 2>nul
echo.

echo 测试完成！
echo.
pause
