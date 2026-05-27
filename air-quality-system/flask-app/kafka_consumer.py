"""
Kafka消费者 - 消费实时空气质量数据并存入数据库
"""

import json
import os
import threading
from datetime import datetime
from kafka import KafkaConsumer
import pymysql

class AirQualityConsumer:
    def __init__(self):
        self.kafka_servers = os.environ.get('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092')
        self.mysql_config = {
            'host': os.environ.get('MYSQL_HOST', 'mysql'),
            'user': os.environ.get('MYSQL_USER', 'airuser'),
            'password': os.environ.get('MYSQL_PASSWORD', 'airpass123'),
            'database': os.environ.get('MYSQL_DB', 'air_quality'),
            'charset': 'utf8mb4'
        }
        self.running = False
        self.consumer = None

    def get_db_connection(self):
        return pymysql.connect(**self.mysql_config)

    def process_message(self, message):
        """处理单条消息"""
        try:
            data = json.loads(message.value.decode('utf-8'))
            
            conn = self.get_db_connection()
            cursor = conn.cursor()
            
            # 插入实时数据
            sql = """
                INSERT INTO realtime_air_quality 
                (station_id, record_time, pm25, pm10, so2, no2, co, o3, aqi, quality_level, primary_pollutant)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (
                data.get('station_id'),
                data.get('record_time'),
                data.get('pm25'),
                data.get('pm10'),
                data.get('so2'),
                data.get('no2'),
                data.get('co'),
                data.get('o3'),
                data.get('aqi'),
                data.get('quality_level'),
                data.get('primary_pollutant')
            ))
            
            # 检查是否需要触发预警
            self.check_alert(cursor, data)
            
            conn.commit()
            cursor.close()
            conn.close()
            
            print(f"Processed: {data.get('station_name')} - AQI: {data.get('aqi')}")
            
        except Exception as e:
            print(f"Error processing message: {e}")

    def check_alert(self, cursor, data):
        """检查是否需要触发预警"""
        aqi = data.get('aqi', 0)
        pm25 = data.get('pm25', 0)
        
        alert_level = None
        if aqi > 200 or pm25 > 150:
            alert_level = 'red'
        elif aqi > 150 or pm25 > 115:
            alert_level = 'orange'
        elif aqi > 100 or pm25 > 75:
            alert_level = 'yellow'
        
        if alert_level:
            sql = """
                INSERT INTO alert_records 
                (station_id, alert_time, alert_type, alert_level, pollutant, current_value, threshold_value, message)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            if aqi > pm25 * 2:
                pollutant = 'AQI'
                current_value = aqi
                threshold = 200 if alert_level == 'red' else (150 if alert_level == 'orange' else 100)
            else:
                pollutant = 'PM2.5'
                current_value = pm25
                threshold = 150 if alert_level == 'red' else (115 if alert_level == 'orange' else 75)
            
            message = f"{data.get('station_name')}空气质量{alert_level}预警：{pollutant}当前值{current_value}，超过阈值{threshold}"
            
            cursor.execute(sql, (
                data.get('station_id'),
                datetime.now(),
                'realtime',
                alert_level,
                pollutant,
                current_value,
                threshold,
                message
            ))

    def start(self):
        """启动消费者"""
        self.running = True
        
        try:
            self.consumer = KafkaConsumer(
                'air-quality-raw',
                bootstrap_servers=self.kafka_servers,
                auto_offset_reset='latest',
                enable_auto_commit=True,
                group_id='flask-consumer-group',
                value_deserializer=lambda x: x
            )
            
            print("Kafka consumer started, waiting for messages...")
            
            for message in self.consumer:
                if not self.running:
                    break
                self.process_message(message)
                
        except Exception as e:
            print(f"Kafka consumer error: {e}")
        finally:
            if self.consumer:
                self.consumer.close()

    def stop(self):
        """停止消费者"""
        self.running = False


def start_consumer_thread():
    """在后台线程启动消费者"""
    consumer = AirQualityConsumer()
    thread = threading.Thread(target=consumer.start, daemon=True)
    thread.start()
    return consumer


if __name__ == '__main__':
    consumer = AirQualityConsumer()
    consumer.start()
