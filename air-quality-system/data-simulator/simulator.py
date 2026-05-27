"""
空气质量数据模拟器
模拟多个监测站点的实时空气质量数据，发送到Kafka和Flume
"""

import json
import os
import random
import time
from datetime import datetime
from kafka import KafkaProducer
import numpy as np

# 监测站点配置
STATIONS = [
    {"id": 1, "code": "BJ001", "name": "北京朝阳站", "city": "北京"},
    {"id": 2, "code": "BJ002", "name": "北京海淀站", "city": "北京"},
    {"id": 3, "code": "BJ003", "name": "北京东城站", "city": "北京"},
    {"id": 4, "code": "SH001", "name": "上海浦东站", "city": "上海"},
    {"id": 5, "code": "SH002", "name": "上海徐汇站", "city": "上海"},
    {"id": 6, "code": "GZ001", "name": "广州天河站", "city": "广州"},
    {"id": 7, "code": "GZ002", "name": "广州越秀站", "city": "广州"},
    {"id": 8, "code": "SZ001", "name": "深圳福田站", "city": "深圳"},
]

# 污染物基准值和波动范围
POLLUTANT_CONFIG = {
    "pm25": {"base": 35, "std": 20, "min": 5, "max": 300},
    "pm10": {"base": 50, "std": 30, "min": 10, "max": 500},
    "so2": {"base": 15, "std": 10, "min": 2, "max": 150},
    "no2": {"base": 40, "std": 20, "min": 5, "max": 200},
    "co": {"base": 0.8, "std": 0.3, "min": 0.1, "max": 5},
    "o3": {"base": 80, "std": 30, "min": 10, "max": 300},
}

def calculate_aqi(pm25, pm10, so2, no2, co, o3):
    """计算AQI指数"""
    # 简化的AQI计算
    iaqi_pm25 = min(500, pm25 * 2)
    iaqi_pm10 = min(500, pm10 * 1.5)
    iaqi_so2 = min(500, so2 * 2)
    iaqi_no2 = min(500, no2 * 1.5)
    iaqi_co = min(500, co * 50)
    iaqi_o3 = min(500, o3 * 1.2)
    
    return int(max(iaqi_pm25, iaqi_pm10, iaqi_so2, iaqi_no2, iaqi_co, iaqi_o3))

def get_quality_level(aqi):
    """根据AQI获取空气质量等级"""
    if aqi <= 50:
        return "优"
    elif aqi <= 100:
        return "良"
    elif aqi <= 150:
        return "轻度污染"
    elif aqi <= 200:
        return "中度污染"
    elif aqi <= 300:
        return "重度污染"
    else:
        return "严重污染"

def get_primary_pollutant(pm25, pm10, so2, no2, co, o3):
    """获取首要污染物"""
    pollutants = {
        "PM2.5": pm25 * 2,
        "PM10": pm10 * 1.5,
        "SO2": so2 * 2,
        "NO2": no2 * 1.5,
        "CO": co * 50,
        "O3": o3 * 1.2
    }
    return max(pollutants, key=pollutants.get)

def generate_data(station, hour):
    """生成单个站点的空气质量数据"""
    # 根据时间调整基准值（模拟日变化）
    time_factor = 1 + 0.3 * np.sin((hour - 8) * np.pi / 12)
    
    # 生成各污染物浓度
    pm25 = max(POLLUTANT_CONFIG["pm25"]["min"], 
               min(POLLUTANT_CONFIG["pm25"]["max"],
                   np.random.normal(POLLUTANT_CONFIG["pm25"]["base"] * time_factor, 
                                   POLLUTANT_CONFIG["pm25"]["std"])))
    pm10 = max(POLLUTANT_CONFIG["pm10"]["min"],
               min(POLLUTANT_CONFIG["pm10"]["max"],
                   np.random.normal(POLLUTANT_CONFIG["pm10"]["base"] * time_factor,
                                   POLLUTANT_CONFIG["pm10"]["std"])))
    so2 = max(POLLUTANT_CONFIG["so2"]["min"],
              min(POLLUTANT_CONFIG["so2"]["max"],
                  np.random.normal(POLLUTANT_CONFIG["so2"]["base"],
                                  POLLUTANT_CONFIG["so2"]["std"])))
    no2 = max(POLLUTANT_CONFIG["no2"]["min"],
              min(POLLUTANT_CONFIG["no2"]["max"],
                  np.random.normal(POLLUTANT_CONFIG["no2"]["base"] * time_factor,
                                  POLLUTANT_CONFIG["no2"]["std"])))
    co = max(POLLUTANT_CONFIG["co"]["min"],
             min(POLLUTANT_CONFIG["co"]["max"],
                 np.random.normal(POLLUTANT_CONFIG["co"]["base"],
                                 POLLUTANT_CONFIG["co"]["std"])))
    o3 = max(POLLUTANT_CONFIG["o3"]["min"],
             min(POLLUTANT_CONFIG["o3"]["max"],
                 np.random.normal(POLLUTANT_CONFIG["o3"]["base"] * (2 - time_factor),
                                 POLLUTANT_CONFIG["o3"]["std"])))
    
    aqi = calculate_aqi(pm25, pm10, so2, no2, co, o3)
    quality_level = get_quality_level(aqi)
    primary_pollutant = get_primary_pollutant(pm25, pm10, so2, no2, co, o3)
    
    return {
        "station_id": station["id"],
        "station_code": station["code"],
        "station_name": station["name"],
        "city": station["city"],
        "record_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "pm25": round(pm25, 2),
        "pm10": round(pm10, 2),
        "so2": round(so2, 2),
        "no2": round(no2, 2),
        "co": round(co, 2),
        "o3": round(o3, 2),
        "aqi": aqi,
        "quality_level": quality_level,
        "primary_pollutant": primary_pollutant
    }

def write_to_file(data, output_dir="/data/flume-source"):
    """写入文件供Flume采集"""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"air_quality_{datetime.now().strftime('%Y%m%d%H%M%S')}_{random.randint(1000, 9999)}.json"
    filepath = os.path.join(output_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    print(f"Written to file: {filepath}")

def main():
    """主函数"""
    kafka_servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:29092")
    
    # 等待Kafka启动
    print("Waiting for Kafka to be ready...")
    time.sleep(30)
    
    # 创建Kafka生产者
    producer = None
    retry_count = 0
    while producer is None and retry_count < 10:
        try:
            producer = KafkaProducer(
                bootstrap_servers=kafka_servers,
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                api_version=(0, 10, 1)
            )
            print("Connected to Kafka successfully!")
        except Exception as e:
            print(f"Failed to connect to Kafka: {e}, retrying...")
            retry_count += 1
            time.sleep(10)
    
    if producer is None:
        print("Could not connect to Kafka, will only write to files")
    
    print("Starting data simulation...")
    
    while True:
        current_hour = datetime.now().hour
        
        for station in STATIONS:
            data = generate_data(station, current_hour)
            
            # 发送到Kafka
            if producer:
                try:
                    producer.send('air-quality-raw', value=data)
                    print(f"Sent to Kafka: {station['name']} - AQI: {data['aqi']}")
                except Exception as e:
                    print(f"Failed to send to Kafka: {e}")
            
            # 同时写入文件供Flume采集
            write_to_file(data)
        
        if producer:
            producer.flush()
        
        # 每分钟生成一次数据
        time.sleep(60)

if __name__ == "__main__":
    main()
