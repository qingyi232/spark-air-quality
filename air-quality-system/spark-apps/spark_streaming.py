"""
Spark Streaming 实时数据分析模块
实现实时空气质量指数计算、污染物排名等功能
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
import json

# 创建SparkSession
spark = SparkSession.builder \
    .appName("AirQualityStreaming") \
    .config("spark.jars.packages", "org.apache.spark:spark-sql-kafka-0-10_2.12:3.1.1") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# 定义数据Schema
air_quality_schema = StructType([
    StructField("station_id", IntegerType(), True),
    StructField("station_code", StringType(), True),
    StructField("station_name", StringType(), True),
    StructField("city", StringType(), True),
    StructField("record_time", StringType(), True),
    StructField("pm25", DoubleType(), True),
    StructField("pm10", DoubleType(), True),
    StructField("so2", DoubleType(), True),
    StructField("no2", DoubleType(), True),
    StructField("co", DoubleType(), True),
    StructField("o3", DoubleType(), True),
    StructField("aqi", IntegerType(), True),
    StructField("quality_level", StringType(), True),
    StructField("primary_pollutant", StringType(), True)
])

# 从Kafka读取数据流
df = spark \
    .readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:29092") \
    .option("subscribe", "air-quality-raw") \
    .option("startingOffsets", "latest") \
    .load()

# 解析JSON数据
parsed_df = df.select(
    from_json(col("value").cast("string"), air_quality_schema).alias("data")
).select("data.*")

# 添加时间戳列
parsed_df = parsed_df.withColumn(
    "event_time", 
    to_timestamp(col("record_time"), "yyyy-MM-dd HH:mm:ss")
)

# 实时AQI统计 - 按城市分组
city_stats = parsed_df \
    .withWatermark("event_time", "5 minutes") \
    .groupBy(
        window(col("event_time"), "5 minutes"),
        col("city")
    ) \
    .agg(
        avg("aqi").alias("avg_aqi"),
        max("aqi").alias("max_aqi"),
        min("aqi").alias("min_aqi"),
        avg("pm25").alias("avg_pm25"),
        avg("pm10").alias("avg_pm10"),
        count("*").alias("record_count")
    )

# 污染物排名 - 找出各城市最高污染站点
station_ranking = parsed_df \
    .withWatermark("event_time", "5 minutes") \
    .groupBy(
        window(col("event_time"), "5 minutes"),
        col("station_name"),
        col("city")
    ) \
    .agg(
        avg("aqi").alias("avg_aqi"),
        last("quality_level").alias("quality_level")
    ) \
    .orderBy(desc("avg_aqi"))

# 预警检测 - AQI超过阈值
alerts = parsed_df \
    .filter(col("aqi") > 100) \
    .select(
        col("station_id"),
        col("station_name"),
        col("city"),
        col("record_time"),
        col("aqi"),
        col("quality_level"),
        col("primary_pollutant"),
        when(col("aqi") > 200, "red")
        .when(col("aqi") > 150, "orange")
        .otherwise("yellow").alias("alert_level")
    )

# 输出到控制台（调试用）
query_stats = city_stats \
    .writeStream \
    .outputMode("update") \
    .format("console") \
    .option("truncate", False) \
    .trigger(processingTime="30 seconds") \
    .start()

# 输出预警到Kafka
query_alerts = alerts \
    .selectExpr("to_json(struct(*)) AS value") \
    .writeStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:29092") \
    .option("topic", "air-quality-alerts") \
    .option("checkpointLocation", "/tmp/checkpoint/alerts") \
    .outputMode("append") \
    .start()

# 输出处理后的数据到Kafka供其他服务消费
query_processed = parsed_df \
    .selectExpr("to_json(struct(*)) AS value") \
    .writeStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:29092") \
    .option("topic", "air-quality-processed") \
    .option("checkpointLocation", "/tmp/checkpoint/processed") \
    .outputMode("append") \
    .start()

# 等待所有流查询
spark.streams.awaitAnyTermination()
