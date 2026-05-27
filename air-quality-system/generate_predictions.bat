@echo off
echo ========================================
echo 生成空气质量预测数据
echo ========================================
echo.

docker exec -it flask-app python /spark-apps/run_prediction.py

echo.
echo ========================================
echo 预测数据生成完成！
echo 请刷新预测页面查看结果
echo ========================================
pause
