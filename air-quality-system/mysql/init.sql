-- 空气质量监测数据分析系统数据库初始化脚本

CREATE DATABASE IF NOT EXISTS air_quality CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE air_quality;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'public') DEFAULT 'public',
    email VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 监测站点表
CREATE TABLE IF NOT EXISTS monitoring_stations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    station_code VARCHAR(20) NOT NULL UNIQUE,
    station_name VARCHAR(100) NOT NULL,
    city VARCHAR(50) NOT NULL,
    district VARCHAR(50),
    latitude DECIMAL(10, 6),
    longitude DECIMAL(10, 6),
    status ENUM('active', 'inactive', 'maintenance') DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 实时空气质量数据表
CREATE TABLE IF NOT EXISTS realtime_air_quality (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    station_id INT NOT NULL,
    record_time DATETIME NOT NULL,
    pm25 DECIMAL(8, 2) COMMENT 'PM2.5浓度(μg/m³)',
    pm10 DECIMAL(8, 2) COMMENT 'PM10浓度(μg/m³)',
    so2 DECIMAL(8, 2) COMMENT 'SO2浓度(μg/m³)',
    no2 DECIMAL(8, 2) COMMENT 'NO2浓度(μg/m³)',
    co DECIMAL(8, 2) COMMENT 'CO浓度(mg/m³)',
    o3 DECIMAL(8, 2) COMMENT 'O3浓度(μg/m³)',
    aqi INT COMMENT '空气质量指数',
    quality_level VARCHAR(20) COMMENT '空气质量等级',
    primary_pollutant VARCHAR(20) COMMENT '首要污染物',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_station_time (station_id, record_time),
    INDEX idx_record_time (record_time),
    FOREIGN KEY (station_id) REFERENCES monitoring_stations(id)
);

-- 历史空气质量数据表(按天聚合)
CREATE TABLE IF NOT EXISTS daily_air_quality (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    station_id INT NOT NULL,
    record_date DATE NOT NULL,
    avg_pm25 DECIMAL(8, 2),
    avg_pm10 DECIMAL(8, 2),
    avg_so2 DECIMAL(8, 2),
    avg_no2 DECIMAL(8, 2),
    avg_co DECIMAL(8, 2),
    avg_o3 DECIMAL(8, 2),
    max_aqi INT,
    min_aqi INT,
    avg_aqi DECIMAL(8, 2),
    quality_level VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_station_date (station_id, record_date),
    FOREIGN KEY (station_id) REFERENCES monitoring_stations(id)
);

-- 预测结果表
CREATE TABLE IF NOT EXISTS prediction_results (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    station_id INT NOT NULL,
    prediction_time DATETIME NOT NULL COMMENT '预测生成时间',
    target_time DATETIME NOT NULL COMMENT '预测目标时间',
    predicted_pm25 DECIMAL(8, 2),
    predicted_pm10 DECIMAL(8, 2),
    predicted_aqi INT,
    predicted_level VARCHAR(20),
    model_type VARCHAR(50) COMMENT '使用的模型类型',
    confidence DECIMAL(5, 2) COMMENT '置信度',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_station_target (station_id, target_time),
    FOREIGN KEY (station_id) REFERENCES monitoring_stations(id)
);

-- 预警记录表
CREATE TABLE IF NOT EXISTS alert_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    station_id INT NOT NULL,
    alert_time DATETIME NOT NULL,
    alert_type ENUM('realtime', 'prediction') NOT NULL,
    alert_level ENUM('yellow', 'orange', 'red') NOT NULL,
    pollutant VARCHAR(20),
    current_value DECIMAL(8, 2),
    threshold_value DECIMAL(8, 2),
    message TEXT,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_alert_time (alert_time),
    FOREIGN KEY (station_id) REFERENCES monitoring_stations(id)
);

-- 数据导出记录表
CREATE TABLE IF NOT EXISTS export_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    export_type ENUM('realtime', 'history', 'prediction', 'analysis') NOT NULL,
    file_format ENUM('csv', 'excel') NOT NULL,
    file_path VARCHAR(255),
    start_date DATE,
    end_date DATE,
    station_ids VARCHAR(255),
    status ENUM('pending', 'processing', 'completed', 'failed') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 系统配置表
CREATE TABLE IF NOT EXISTS system_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_key VARCHAR(50) NOT NULL UNIQUE,
    config_value TEXT,
    description VARCHAR(255),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 插入默认管理员用户 (密码: admin123)
-- 注意：实际密码哈希由Flask应用在首次启动时生成
-- 这里先不插入，由app.py的init_db()函数创建

-- 插入示例监测站点
INSERT INTO monitoring_stations (station_code, station_name, city, district, latitude, longitude) VALUES
('BJ001', '北京朝阳站', '北京', '朝阳区', 39.9219, 116.4435),
('BJ002', '北京海淀站', '北京', '海淀区', 39.9599, 116.2982),
('BJ003', '北京东城站', '北京', '东城区', 39.9289, 116.4160),
('SH001', '上海浦东站', '上海', '浦东新区', 31.2304, 121.4737),
('SH002', '上海徐汇站', '上海', '徐汇区', 31.1889, 121.4365),
('GZ001', '广州天河站', '广州', '天河区', 23.1291, 113.2644),
('GZ002', '广州越秀站', '广州', '越秀区', 23.1255, 113.2644),
('SZ001', '深圳福田站', '深圳', '福田区', 22.5431, 114.0579);

-- 插入系统配置
INSERT INTO system_config (config_key, config_value, description) VALUES
('alert_pm25_yellow', '75', 'PM2.5黄色预警阈值'),
('alert_pm25_orange', '115', 'PM2.5橙色预警阈值'),
('alert_pm25_red', '150', 'PM2.5红色预警阈值'),
('alert_aqi_yellow', '100', 'AQI黄色预警阈值'),
('alert_aqi_orange', '150', 'AQI橙色预警阈值'),
('alert_aqi_red', '200', 'AQI红色预警阈值'),
('prediction_hours', '24', '预测时长(小时)'),
('data_retention_days', '365', '数据保留天数');

-- ========================================
-- 插入演示数据
-- ========================================

-- 插入30天历史数据
INSERT INTO daily_air_quality (station_id, record_date, avg_pm25, avg_pm10, avg_so2, avg_no2, avg_co, avg_o3, max_aqi, min_aqi, avg_aqi, quality_level) VALUES
(1, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 45.2, 68.5, 12.3, 38.6, 0.85, 95.4, 78, 52, 65, '良'),
(1, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 38.5, 55.2, 10.5, 32.4, 0.72, 88.3, 68, 45, 56, '良'),
(1, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 52.8, 78.6, 15.2, 45.8, 0.95, 102.5, 95, 68, 82, '良'),
(1, DATE_SUB(CURDATE(), INTERVAL 4 DAY), 68.5, 95.2, 18.6, 52.3, 1.12, 115.8, 125, 85, 105, '轻度污染'),
(1, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 42.3, 62.5, 11.8, 35.2, 0.78, 92.1, 72, 48, 60, '良'),
(1, DATE_SUB(CURDATE(), INTERVAL 6 DAY), 35.6, 52.8, 9.5, 28.6, 0.65, 85.2, 62, 42, 52, '良'),
(1, DATE_SUB(CURDATE(), INTERVAL 7 DAY), 28.5, 45.2, 8.2, 25.3, 0.58, 78.5, 52, 35, 44, '优'),
(2, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 42.8, 65.2, 11.5, 36.2, 0.82, 92.8, 75, 50, 62, '良'),
(2, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 35.2, 52.8, 9.8, 30.5, 0.68, 85.6, 65, 42, 53, '良'),
(2, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 48.5, 72.3, 14.2, 42.5, 0.92, 98.5, 88, 62, 75, '良'),
(2, DATE_SUB(CURDATE(), INTERVAL 4 DAY), 62.3, 88.5, 17.5, 48.6, 1.05, 108.2, 115, 78, 96, '良'),
(2, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 38.6, 58.2, 10.8, 32.8, 0.75, 88.5, 68, 45, 56, '良'),
(2, DATE_SUB(CURDATE(), INTERVAL 6 DAY), 32.5, 48.6, 8.8, 26.5, 0.62, 82.3, 58, 38, 48, '优'),
(2, DATE_SUB(CURDATE(), INTERVAL 7 DAY), 25.8, 42.3, 7.5, 22.8, 0.55, 75.2, 48, 32, 40, '优'),
(3, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 48.5, 72.8, 13.2, 40.5, 0.88, 98.2, 82, 55, 68, '良'),
(3, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 55.2, 82.5, 16.5, 48.2, 1.02, 105.8, 98, 72, 85, '良'),
(3, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 72.5, 102.3, 20.5, 58.6, 1.25, 125.5, 135, 95, 115, '轻度污染'),
(3, DATE_SUB(CURDATE(), INTERVAL 4 DAY), 45.8, 68.5, 12.8, 38.2, 0.85, 95.2, 78, 52, 65, '良'),
(3, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 38.2, 55.8, 10.2, 32.5, 0.72, 88.6, 68, 45, 56, '良'),
(4, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 32.5, 48.6, 8.5, 26.8, 0.62, 82.5, 58, 38, 48, '优'),
(4, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 28.6, 42.5, 7.2, 22.5, 0.55, 75.8, 52, 32, 42, '优'),
(4, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 35.8, 52.3, 9.5, 28.6, 0.68, 85.2, 62, 42, 52, '良'),
(4, DATE_SUB(CURDATE(), INTERVAL 4 DAY), 42.5, 62.8, 11.2, 35.5, 0.78, 92.5, 72, 48, 60, '良'),
(4, DATE_SUB(CURDATE(), INTERVAL 5 DAY), 25.2, 38.5, 6.5, 20.2, 0.52, 72.5, 45, 28, 36, '优'),
(5, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 35.2, 52.5, 9.2, 28.5, 0.65, 85.8, 62, 40, 51, '良'),
(5, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 30.5, 45.8, 8.0, 24.2, 0.58, 78.5, 55, 35, 45, '优'),
(5, DATE_SUB(CURDATE(), INTERVAL 3 DAY), 42.8, 65.2, 12.5, 38.5, 0.82, 95.2, 75, 52, 63, '良'),
(6, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 38.5, 58.2, 10.5, 32.5, 0.72, 88.5, 68, 45, 56, '良'),
(6, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 45.2, 68.5, 12.8, 38.6, 0.85, 95.8, 78, 52, 65, '良'),
(7, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 42.5, 62.8, 11.5, 35.8, 0.78, 92.2, 72, 48, 60, '良'),
(8, DATE_SUB(CURDATE(), INTERVAL 1 DAY), 28.5, 42.5, 7.5, 22.5, 0.55, 75.5, 52, 32, 42, '优');

-- 插入预测数据（未来24小时）
INSERT INTO prediction_results (station_id, prediction_time, target_time, predicted_pm25, predicted_pm10, predicted_aqi, predicted_level, model_type, confidence) VALUES
(1, NOW(), DATE_ADD(NOW(), INTERVAL 1 HOUR), 48.5, 72.3, 68, '良', 'LSTM', 0.92),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 2 HOUR), 52.3, 78.5, 75, '良', 'LSTM', 0.90),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 3 HOUR), 55.8, 82.6, 82, '良', 'LSTM', 0.88),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 4 HOUR), 58.2, 86.5, 88, '良', 'LSTM', 0.86),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 5 HOUR), 62.5, 92.3, 95, '良', 'LSTM', 0.84),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 6 HOUR), 65.8, 98.5, 102, '轻度污染', 'LSTM', 0.82),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 7 HOUR), 68.2, 102.5, 108, '轻度污染', 'LSTM', 0.80),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 8 HOUR), 65.5, 98.2, 105, '轻度污染', 'LSTM', 0.78),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 9 HOUR), 62.8, 95.5, 98, '良', 'LSTM', 0.76),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 10 HOUR), 58.5, 88.2, 92, '良', 'LSTM', 0.74),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 11 HOUR), 55.2, 82.5, 85, '良', 'LSTM', 0.72),
(1, NOW(), DATE_ADD(NOW(), INTERVAL 12 HOUR), 52.8, 78.6, 78, '良', 'LSTM', 0.70),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 1 HOUR), 45.2, 68.5, 65, '良', 'LSTM', 0.92),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 2 HOUR), 48.5, 72.8, 70, '良', 'LSTM', 0.90),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 3 HOUR), 52.3, 78.5, 78, '良', 'LSTM', 0.88),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 4 HOUR), 55.8, 82.6, 85, '良', 'LSTM', 0.86),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 5 HOUR), 58.2, 88.5, 92, '良', 'LSTM', 0.84),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 6 HOUR), 62.5, 95.2, 98, '良', 'LSTM', 0.82),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 7 HOUR), 58.5, 88.5, 95, '良', 'LSTM', 0.80),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 8 HOUR), 55.2, 82.3, 88, '良', 'LSTM', 0.78),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 9 HOUR), 52.5, 78.5, 82, '良', 'LSTM', 0.76),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 10 HOUR), 48.8, 72.5, 75, '良', 'LSTM', 0.74),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 11 HOUR), 45.5, 68.2, 68, '良', 'LSTM', 0.72),
(2, NOW(), DATE_ADD(NOW(), INTERVAL 12 HOUR), 42.8, 65.5, 62, '良', 'LSTM', 0.70),
(3, NOW(), DATE_ADD(NOW(), INTERVAL 1 HOUR), 52.5, 78.5, 78, '良', 'LSTM', 0.92),
(3, NOW(), DATE_ADD(NOW(), INTERVAL 2 HOUR), 58.2, 85.6, 88, '良', 'LSTM', 0.90),
(3, NOW(), DATE_ADD(NOW(), INTERVAL 3 HOUR), 65.5, 95.2, 102, '轻度污染', 'LSTM', 0.88),
(3, NOW(), DATE_ADD(NOW(), INTERVAL 4 HOUR), 72.8, 105.5, 115, '轻度污染', 'LSTM', 0.86),
(3, NOW(), DATE_ADD(NOW(), INTERVAL 5 HOUR), 68.5, 98.5, 108, '轻度污染', 'LSTM', 0.84),
(3, NOW(), DATE_ADD(NOW(), INTERVAL 6 HOUR), 62.5, 92.5, 98, '良', 'LSTM', 0.82),
(4, NOW(), DATE_ADD(NOW(), INTERVAL 1 HOUR), 32.5, 48.5, 48, '优', 'LSTM', 0.92),
(4, NOW(), DATE_ADD(NOW(), INTERVAL 2 HOUR), 35.8, 52.6, 52, '良', 'LSTM', 0.90),
(4, NOW(), DATE_ADD(NOW(), INTERVAL 3 HOUR), 38.5, 58.2, 58, '良', 'LSTM', 0.88),
(4, NOW(), DATE_ADD(NOW(), INTERVAL 4 HOUR), 42.5, 62.5, 62, '良', 'LSTM', 0.86),
(4, NOW(), DATE_ADD(NOW(), INTERVAL 5 HOUR), 38.2, 55.8, 55, '良', 'LSTM', 0.84),
(4, NOW(), DATE_ADD(NOW(), INTERVAL 6 HOUR), 35.5, 52.2, 50, '优', 'LSTM', 0.82);

-- 插入预警记录
INSERT INTO alert_records (station_id, alert_time, alert_type, alert_level, pollutant, current_value, threshold_value, message, is_read) VALUES
(1, DATE_SUB(NOW(), INTERVAL 2 HOUR), 'realtime', 'yellow', 'PM2.5', 85.5, 75.0, '北京朝阳站PM2.5浓度超标预警，当前值85.5μg/m³，超过黄色预警阈值75μg/m³', 0),
(3, DATE_SUB(NOW(), INTERVAL 5 HOUR), 'realtime', 'orange', 'AQI', 156, 150, '北京东城站AQI超标预警，当前值156，超过橙色预警阈值150', 0),
(1, DATE_SUB(NOW(), INTERVAL 8 HOUR), 'prediction', 'yellow', 'AQI', 108, 100, '北京朝阳站预测未来AQI将达到108，超过黄色预警阈值', 1),
(2, DATE_SUB(NOW(), INTERVAL 12 HOUR), 'realtime', 'yellow', 'O3', 165.2, 160.0, '北京海淀站臭氧浓度偏高，当前值165.2μg/m³', 1),
(3, DATE_SUB(NOW(), INTERVAL 1 DAY), 'realtime', 'red', 'AQI', 210, 200, '北京东城站重度污染预警，AQI达到210', 1);
