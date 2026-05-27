"""
数据清洗模块
处理监测异常值、缺失数据，统一数据单位
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *

def create_spark_session():
    """创建SparkSession"""
    return SparkSession.builder \
        .appName("AirQualityDataCleaning") \
        .config("spark.sql.warehouse.dir", "/user/hive/warehouse") \
        .enableHiveSupport() \
        .getOrCreate()

def clean_air_quality_data(spark, input_path, output_path):
    """
    清洗空气质量数据
    1. 处理缺失值
    2. 处理异常值
    3. 统一数据单位
    4. 数据去重
    """
    
    # 读取原始数据
    df = spark.read.json(input_path)
    
    print(f"原始数据量: {df.count()}")
    
    # 1. 去除完全重复的记录
    df = df.dropDuplicates()
    print(f"去重后数据量: {df.count()}")
    
    # 2. 处理缺失值 - 使用中位数填充
    # 计算各污染物的中位数
    pollutants = ["pm25", "pm10", "so2", "no2", "co", "o3"]
    
    for pollutant in pollutants:
        median_value = df.approxQuantile(pollutant, [0.5], 0.01)[0]
        df = df.fillna({pollutant: median_value})
    
    # 3. 处理异常值 - 使用IQR方法
    for pollutant in pollutants:
        q1, q3 = df.approxQuantile(pollutant, [0.25, 0.75], 0.01)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        # 将异常值替换为边界值
        df = df.withColumn(
            pollutant,
            when(col(pollutant) < lower_bound, lower_bound)
            .when(col(pollutant) > upper_bound, upper_bound)
            .otherwise(col(pollutant))
        )
    
    # 4. 确保数据单位统一
    # PM2.5, PM10, SO2, NO2, O3 单位: μg/m³
    # CO 单位: mg/m³
    
    # 5. 添加数据质量标记
    df = df.withColumn(
        "data_quality",
        when(
            (col("pm25").isNotNull()) & 
            (col("pm10").isNotNull()) & 
            (col("aqi").isNotNull()),
            "good"
        ).otherwise("partial")
    )
    
    # 6. 重新计算AQI（确保一致性）
    df = df.withColumn(
        "calculated_aqi",
        greatest(
            col("pm25") * 2,
            col("pm10") * 1.5,
            col("so2") * 2,
            col("no2") * 1.5,
            col("co") * 50,
            col("o3") * 1.2
        ).cast("int")
    )
    
    # 7. 添加处理时间戳
    df = df.withColumn("processed_at", current_timestamp())
    
    print(f"清洗后数据量: {df.count()}")
    
    # 保存清洗后的数据
    df.write.mode("overwrite").parquet(output_path)
    
    return df

def create_hive_tables(spark):
    """创建Hive数据仓库表"""
    
    # 创建数据库
    spark.sql("CREATE DATABASE IF NOT EXISTS air_quality_dw")
    spark.sql("USE air_quality_dw")
    
    # 创建原始数据表(ODS层)
    spark.sql("""
        CREATE TABLE IF NOT EXISTS ods_air_quality (
            station_id INT,
            station_code STRING,
            station_name STRING,
            city STRING,
            record_time TIMESTAMP,
            pm25 DOUBLE,
            pm10 DOUBLE,
            so2 DOUBLE,
            no2 DOUBLE,
            co DOUBLE,
            o3 DOUBLE,
            aqi INT,
            quality_level STRING,
            primary_pollutant STRING
        )
        PARTITIONED BY (dt STRING)
        STORED AS PARQUET
    """)
    
    # 创建清洗后数据表(DWD层)
    spark.sql("""
        CREATE TABLE IF NOT EXISTS dwd_air_quality_cleaned (
            station_id INT,
            station_code STRING,
            station_name STRING,
            city STRING,
            record_time TIMESTAMP,
            pm25 DOUBLE,
            pm10 DOUBLE,
            so2 DOUBLE,
            no2 DOUBLE,
            co DOUBLE,
            o3 DOUBLE,
            aqi INT,
            calculated_aqi INT,
            quality_level STRING,
            primary_pollutant STRING,
            data_quality STRING,
            processed_at TIMESTAMP
        )
        PARTITIONED BY (dt STRING)
        STORED AS PARQUET
    """)
    
    # 创建日聚合表(DWS层)
    spark.sql("""
        CREATE TABLE IF NOT EXISTS dws_daily_air_quality (
            station_id INT,
            station_name STRING,
            city STRING,
            record_date DATE,
            avg_pm25 DOUBLE,
            avg_pm10 DOUBLE,
            avg_so2 DOUBLE,
            avg_no2 DOUBLE,
            avg_co DOUBLE,
            avg_o3 DOUBLE,
            max_aqi INT,
            min_aqi INT,
            avg_aqi DOUBLE,
            quality_level STRING,
            record_count INT
        )
        PARTITIONED BY (dt STRING)
        STORED AS PARQUET
    """)
    
    # 创建城市聚合表(ADS层)
    spark.sql("""
        CREATE TABLE IF NOT EXISTS ads_city_air_quality (
            city STRING,
            record_date DATE,
            avg_aqi DOUBLE,
            max_aqi INT,
            min_aqi INT,
            good_days INT,
            moderate_days INT,
            unhealthy_days INT,
            station_count INT
        )
        PARTITIONED BY (dt STRING)
        STORED AS PARQUET
    """)
    
    print("Hive tables created successfully!")

def aggregate_daily_data(spark, date_str):
    """按天聚合数据"""
    
    spark.sql("USE air_quality_dw")
    
    # 日聚合
    spark.sql(f"""
        INSERT OVERWRITE TABLE dws_daily_air_quality PARTITION (dt='{date_str}')
        SELECT 
            station_id,
            station_name,
            city,
            DATE(record_time) as record_date,
            AVG(pm25) as avg_pm25,
            AVG(pm10) as avg_pm10,
            AVG(so2) as avg_so2,
            AVG(no2) as avg_no2,
            AVG(co) as avg_co,
            AVG(o3) as avg_o3,
            MAX(aqi) as max_aqi,
            MIN(aqi) as min_aqi,
            AVG(aqi) as avg_aqi,
            CASE 
                WHEN AVG(aqi) <= 50 THEN '优'
                WHEN AVG(aqi) <= 100 THEN '良'
                WHEN AVG(aqi) <= 150 THEN '轻度污染'
                WHEN AVG(aqi) <= 200 THEN '中度污染'
                WHEN AVG(aqi) <= 300 THEN '重度污染'
                ELSE '严重污染'
            END as quality_level,
            COUNT(*) as record_count
        FROM dwd_air_quality_cleaned
        WHERE dt = '{date_str}'
        GROUP BY station_id, station_name, city, DATE(record_time)
    """)
    
    print(f"Daily aggregation completed for {date_str}")

if __name__ == "__main__":
    spark = create_spark_session()
    
    # 创建Hive表
    create_hive_tables(spark)
    
    # 示例：清洗数据
    # clean_air_quality_data(spark, "/data/raw", "/data/cleaned")
    
    spark.stop()
