@echo off
chcp 65001 >nul
echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║     空气质量预测功能 - 快速修复工具                   ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo 正在检查系统状态...
echo.

REM 检查Docker容器状态
docker ps --filter "name=flask-app" --format "{{.Status}}" | findstr /C:"Up" >nul
if errorlevel 1 (
    echo [错误] Flask应用容器未运行
    echo 请先运行: docker-compose up -d
    pause
    exit /b 1
)

echo [✓] Flask应用容器运行正常
echo.

REM 检查MySQL容器状态
docker ps --filter "name=mysql" --format "{{.Status}}" | findstr /C:"Up" >nul
if errorlevel 1 (
    echo [错误] MySQL数据库容器未运行
    echo 请先运行: docker-compose up -d
    pause
    exit /b 1
)

echo [✓] MySQL数据库容器运行正常
echo.
echo ────────────────────────────────────────────────────────
echo.
echo 开始生成预测数据...
echo 这可能需要1-2分钟，请耐心等待...
echo.

docker exec flask-app python /spark-apps/run_prediction.py

if errorlevel 1 (
    echo.
    echo [错误] 预测数据生成失败
    echo.
    echo 可能的原因：
    echo 1. 数据库中没有足够的历史数据
    echo 2. Python依赖包未安装
    echo.
    echo 请查看上方错误信息，或联系技术支持
    pause
    exit /b 1
)

echo.
echo ════════════════════════════════════════════════════════
echo.
echo [✓] 预测数据生成成功！
echo.
echo 下一步操作：
echo 1. 打开浏览器访问: http://localhost:5000/prediction
echo 2. 在页面右上角选择一个监测站点
echo 3. 查看未来24小时的空气质量预测
echo.
echo 提示：系统已配置每小时自动更新预测数据
echo ════════════════════════════════════════════════════════
echo.
pause
