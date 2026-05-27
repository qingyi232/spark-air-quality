-- 直接插入预测数据到数据库
-- 使用方法：docker exec -i mysql mysql -uairuser -pairpass123 air_quality < 直接插入预测数据.sql

-- 为每个站点生成24小时预测数据
INSERT INTO prediction_results 
(station_id, prediction_time, target_time, predicted_pm25, predicted_pm10, predicted_aqi, predicted_level, model_type, confidence)
SELECT 
    s.id as station_id,
    NOW() as prediction_time,
    DATE_ADD(NOW(), INTERVAL n.n HOUR) as target_time,
    CASE 
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 7 AND 9 THEN COALESCE(AVG(r.aqi), 80) * 0.5 + 10
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 17 AND 19 THEN COALESCE(AVG(r.aqi), 80) * 0.5 + 10
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 0 AND 5 THEN COALESCE(AVG(r.aqi), 80) * 0.5 - 5
        ELSE COALESCE(AVG(r.aqi), 80) * 0.5
    END as predicted_pm25,
    CASE 
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 7 AND 9 THEN COALESCE(AVG(r.aqi), 80) * 0.7 + 15
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 17 AND 19 THEN COALESCE(AVG(r.aqi), 80) * 0.7 + 15
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 0 AND 5 THEN COALESCE(AVG(r.aqi), 80) * 0.7 - 10
        ELSE COALESCE(AVG(r.aqi), 80) * 0.7
    END as predicted_pm10,
    CASE 
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 7 AND 9 THEN ROUND(COALESCE(AVG(r.aqi), 80) + 15)
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 17 AND 19 THEN ROUND(COALESCE(AVG(r.aqi), 80) + 15)
        WHEN HOUR(DATE_ADD(NOW(), INTERVAL n.n HOUR)) BETWEEN 0 AND 5 THEN ROUND(COALESCE(AVG(r.aqi), 80) - 10)
        ELSE ROUND(COALESCE(AVG(r.aqi), 80))
    END as predicted_aqi,
    CASE 
        WHEN ROUND(COALESCE(AVG(r.aqi), 80)) <= 50 THEN CONVERT('优' USING utf8mb4)
        WHEN ROUND(COALESCE(AVG(r.aqi), 80)) <= 100 THEN CONVERT('良' USING utf8mb4)
        WHEN ROUND(COALESCE(AVG(r.aqi), 80)) <= 150 THEN CONVERT('轻度污染' USING utf8mb4)
        WHEN ROUND(COALESCE(AVG(r.aqi), 80)) <= 200 THEN CONVERT('中度污染' USING utf8mb4)
        WHEN ROUND(COALESCE(AVG(r.aqi), 80)) <= 300 THEN CONVERT('重度污染' USING utf8mb4)
        ELSE CONVERT('严重污染' USING utf8mb4)
    END as predicted_level,
    'Simple MA' as model_type,
    GREATEST(0.5, 0.9 - n.n * 0.015) as confidence
FROM 
    monitoring_stations s
CROSS JOIN (
    SELECT 1 as n UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL 
    SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL 
    SELECT 9 UNION ALL SELECT 10 UNION ALL SELECT 11 UNION ALL SELECT 12 UNION ALL 
    SELECT 13 UNION ALL SELECT 14 UNION ALL SELECT 15 UNION ALL SELECT 16 UNION ALL 
    SELECT 17 UNION ALL SELECT 18 UNION ALL SELECT 19 UNION ALL SELECT 20 UNION ALL 
    SELECT 21 UNION ALL SELECT 22 UNION ALL SELECT 23 UNION ALL SELECT 24
) n
LEFT JOIN realtime_air_quality r ON r.station_id = s.id 
    AND r.record_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
WHERE s.status = 'active'
GROUP BY s.id, n.n;

SELECT CONVERT('预测数据插入完成！' USING utf8mb4) as message;
SELECT COUNT(*) as total_predictions FROM prediction_results;
