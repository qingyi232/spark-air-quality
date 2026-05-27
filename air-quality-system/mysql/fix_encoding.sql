-- 修复监测站点表中文编码问题
USE air_quality;

-- 禁用外键检查
SET FOREIGN_KEY_CHECKS = 0;

-- 清空相关表
TRUNCATE TABLE alert_records;
TRUNCATE TABLE realtime_air_quality;
TRUNCATE TABLE daily_air_quality;
TRUNCATE TABLE prediction_results;
TRUNCATE TABLE monitoring_stations;

-- 启用外键检查
SET FOREIGN_KEY_CHECKS = 1;

-- 重新插入站点数据（确保UTF-8编码）
INSERT INTO monitoring_stations (id, station_code, station_name, city, district, latitude, longitude) VALUES
(1, 'BJ001', '北京朝阳站', '北京', '朝阳区', 39.9219, 116.4435),
(2, 'BJ002', '北京海淀站', '北京', '海淀区', 39.9599, 116.2982),
(3, 'BJ003', '北京东城站', '北京', '东城区', 39.9289, 116.4160),
(4, 'SH001', '上海浦东站', '上海', '浦东新区', 31.2304, 121.4737),
(5, 'SH002', '上海徐汇站', '上海', '徐汇区', 31.1889, 121.4365),
(6, 'GZ001', '广州天河站', '广州', '天河区', 23.1291, 113.2644),
(7, 'GZ002', '广州越秀站', '广州', '越秀区', 23.1255, 113.2644),
(8, 'SZ001', '深圳福田站', '深圳', '福田区', 22.5431, 114.0579);
