"""
运行空气质量预测并保存到数据库
定期执行此脚本以生成预测数据
"""

import sys
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import pymysql
from sqlalchemy import create_engine
import time

# 添加当前目录到路径
sys.path.append(os.path.dirname(__file__))

# 数据库配置
MYSQL_CONFIG = {
    'host': os.environ.get('MYSQL_HOST', 'mysql'),
    'user': os.environ.get('MYSQL_USER', 'airuser'),
    'password': os.environ.get('MYSQL_PASSWORD', 'airpass123'),
    'database': os.environ.get('MYSQL_DB', 'air_quality'),
    'charset': 'utf8mb4'
}

def get_db_connection():
    """获取数据库连接"""
    return pymysql.connect(**MYSQL_CONFIG)

def get_sqlalchemy_engine():
    """获取SQLAlchemy引擎"""
    connection_string = f"mysql+pymysql://{MYSQL_CONFIG['user']}:{MYSQL_CONFIG['password']}@{MYSQL_CONFIG['host']}/{MYSQL_CONFIG['database']}?charset=utf8mb4"
    return create_engine(connection_string)

def fetch_historical_data(station_id, days=30):
    """获取历史数据"""
    engine = get_sqlalchemy_engine()
    
    query = f"""
    SELECT 
        record_time,
        pm25, pm10, so2, no2, co, o3, aqi
    FROM realtime_air_quality
    WHERE station_id = {station_id}
        AND record_time >= DATE_SUB(NOW(), INTERVAL {days} DAY)
    ORDER BY record_time ASC
    """
    
    df = pd.read_sql(query, engine)
    engine.dispose()
    
    return df

def simple_predict(historical_data, hours=24):
    """
    简单预测算法（基于移动平均和趋势）
    如果没有TensorFlow/Statsmodels，使用这个简单方法
    """
    if len(historical_data) < 24:
        # 数据不足，返回平均值
        avg_aqi = historical_data['aqi'].mean() if len(historical_data) > 0 else 80
        return [avg_aqi] * hours
    
    # 使用最近24小时数据
    recent_data = historical_data['aqi'].tail(24).values
    
    # 计算移动平均
    ma_short = np.mean(recent_data[-6:])  # 6小时移动平均
    ma_long = np.mean(recent_data)  # 24小时移动平均
    
    # 计算趋势
    trend = ma_short - ma_long
    
    # 添加日周期模式
    hour_of_day = datetime.now().hour
    predictions = []
    
    for i in range(hours):
        target_hour = (hour_of_day + i + 1) % 24
        
        # 日周期调整（早高峰和晚高峰污染较重）
        if 7 <= target_hour <= 9 or 17 <= target_hour <= 19:
            cycle_adjustment = 15
        elif 0 <= target_hour <= 5:
            cycle_adjustment = -10
        else:
            cycle_adjustment = 0
        
        # 预测值 = 短期均值 + 趋势 + 周期调整 + 随机波动
        pred = ma_short + (trend * (i + 1) / 24) + cycle_adjustment + np.random.normal(0, 5)
        pred = max(10, min(300, pred))  # 限制在合理范围
        
        predictions.append(pred)
    
    return predictions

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

def save_predictions(station_id, predictions):
    """保存预测结果到数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 删除该站点的旧预测数据
        cursor.execute("""
            DELETE FROM prediction_results 
            WHERE station_id = %s
        """, (station_id,))
        
        # 插入新预测数据
        prediction_time = datetime.now()
        
        for i, aqi in enumerate(predictions):
            target_time = prediction_time + timedelta(hours=i+1)
            predicted_aqi = int(aqi)
            predicted_level = get_quality_level(predicted_aqi)
            predicted_pm25 = predicted_aqi * 0.5  # 简单估算
            confidence = max(0.5, 0.9 - (i * 0.015))  # 置信度随时间递减
            
            cursor.execute("""
                INSERT INTO prediction_results 
                (station_id, prediction_time, target_time, predicted_pm25, predicted_pm10, 
                 predicted_aqi, predicted_level, model_type, confidence)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                station_id,
                prediction_time,
                target_time,
                predicted_pm25,
                predicted_aqi * 0.7,  # PM10估算
                predicted_aqi,
                predicted_level,
                'Simple MA',
                confidence
            ))
        
        conn.commit()
        print(f"✓ 站点 {station_id}: 成功保存 {len(predictions)} 条预测数据")
        
    except Exception as e:
        conn.rollback()
        print(f"✗ 站点 {station_id}: 保存预测数据失败 - {e}")
        raise
    finally:
        cursor.close()
        conn.close()

def get_active_stations():
    """获取所有活跃的监测站点"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT id, station_name, city 
            FROM monitoring_stations 
            WHERE status = 'active'
        """)
        stations = cursor.fetchall()
        return stations
    finally:
        cursor.close()
        conn.close()

def run_prediction_for_all_stations():
    """为所有站点运行预测"""
    print("=" * 60)
    print("开始运行空气质量预测")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    try:
        stations = get_active_stations()
        print(f"\n找到 {len(stations)} 个活跃监测站点\n")
        
        success_count = 0
        fail_count = 0
        
        for station_id, station_name, city in stations:
            try:
                print(f"处理站点: {station_name} ({city})")
                
                # 获取历史数据
                historical_data = fetch_historical_data(station_id, days=7)
                
                if len(historical_data) < 10:
                    print(f"  ⚠ 历史数据不足 ({len(historical_data)} 条)，跳过")
                    continue
                
                print(f"  → 获取到 {len(historical_data)} 条历史数据")
                
                # 运行预测
                predictions = simple_predict(historical_data, hours=24)
                print(f"  → 生成 24 小时预测，平均AQI: {np.mean(predictions):.1f}")
                
                # 保存预测结果
                save_predictions(station_id, predictions)
                success_count += 1
                
            except Exception as e:
                print(f"  ✗ 处理失败: {e}")
                fail_count += 1
                continue
        
        print("\n" + "=" * 60)
        print(f"预测完成: 成功 {success_count} 个，失败 {fail_count} 个")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ 预测任务失败: {e}")
        raise

if __name__ == "__main__":
    # 等待数据库就绪
    print("等待数据库连接...")
    max_retries = 30
    for i in range(max_retries):
        try:
            conn = get_db_connection()
            conn.close()
            print("✓ 数据库连接成功")
            break
        except Exception as e:
            if i < max_retries - 1:
                print(f"  尝试 {i+1}/{max_retries}...")
                time.sleep(2)
            else:
                print(f"✗ 无法连接到数据库: {e}")
                sys.exit(1)
    
    # 运行预测
    run_prediction_for_all_stations()
