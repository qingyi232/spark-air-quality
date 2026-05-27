# 基于Spark的空气质量监测数据分析与预测系统

## ⚠️ 重要提示：预测功能使用说明

如果预测页面显示"暂无预测数据"，请运行以下命令生成预测数据：

**Windows系统：**
```cmd
快速修复预测功能.bat
```

**或手动运行：**
```cmd
docker exec flask-app python /spark-apps/run_prediction.py
```

详细说明请查看：[预测功能使用说明.md](预测功能使用说明.md)

---

## 项目概述

本系统是一个完整的空气质量监测数据分析与预测平台，采用大数据技术栈实现实时数据采集、存储、分析、预测和可视化展示。

## 技术架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        Web展示层 (Flask + ECharts)               │
├─────────────────────────────────────────────────────────────────┤
│                        数据服务层 (REST API)                      │
├─────────────────────────────────────────────────────────────────┤
│  实时分析        │   批处理分析      │   机器学习预测              │
│  Spark Streaming │   Spark SQL      │   LSTM + ARIMA             │
├─────────────────────────────────────────────────────────────────┤
│                    数据存储层                                     │
│  HDFS (历史数据)  │  Hive (数据仓库)  │  MySQL (业务数据)          │
├─────────────────────────────────────────────────────────────────┤
│                    消息队列层 (Kafka)                             │
├─────────────────────────────────────────────────────────────────┤
│                    数据采集层 (Flume)                             │
└─────────────────────────────────────────────────────────────────┘
```

## 功能模块

1. **实时数据采集模块** - Flume采集监测站实时数据，支持多源接入
2. **数据存储模块** - HDFS存储历史/实时数据，Hive创建空气质量数据仓库
3. **数据清洗模块** - 处理监测异常值、缺失数据，统一数据单位
4. **实时数据分析模块** - Spark Streaming计算实时空气质量指数、污染物排名
5. **空气质量预测模块** - LSTM+ARIMA机器学习模型预测未来24小时空气质量
6. **数据可视化模块** - ECharts实现污染物浓度趋势图、预测结果对比图
7. **预警提醒模块** - 当预测空气质量超标时，自动触发预警
8. **Web展示模块** - Flask搭建系统，支持公众查询和环保部门管理
9. **数据导出模块** - 支持将分析结果导出为Excel、CSV格式
10. **历史数据查询模块** - 按时间、区域查询历史空气质量数据

## 快速开始

### 环境要求

- Docker Desktop (Windows/Mac) 或 Docker Engine (Linux)
- Docker Compose
- 至少 8GB 内存
- 至少 20GB 磁盘空间

### 一键启动

**Windows系统:**
```bash
双击运行 start.bat
```

**Linux/Mac系统:**
```bash
chmod +x start.sh
./start.sh
```

### 访问地址

| 服务 | 地址 |
|------|------|
| Web系统 | http://localhost:5000 |
| Spark Master | http://localhost:8080 |
| HDFS NameNode | http://localhost:9870 |
| Hive Server | localhost:10000 |

### 默认账号

- 用户名: `admin`
- 密码: `admin123`

## 项目结构

```
air-quality-system/
├── docker-compose.yml      # Docker编排文件
├── hadoop.env              # Hadoop环境配置
├── start.bat/sh            # 一键启动脚本
├── stop.bat/sh             # 停止脚本
├── flask-app/              # Flask Web应用
│   ├── app.py              # 主应用
│   ├── kafka_consumer.py   # Kafka消费者
│   ├── templates/          # 前端模板
│   └── requirements.txt    # Python依赖
├── spark-apps/             # Spark应用
│   ├── spark_streaming.py  # 实时流处理
│   ├── data_cleaning.py    # 数据清洗
│   └── ml_prediction.py    # 机器学习预测
├── flume/                  # Flume配置
│   ├── Dockerfile
│   └── conf/flume.conf
├── data-simulator/         # 数据模拟器
│   ├── Dockerfile
│   └── simulator.py
├── mysql/                  # MySQL初始化
│   └── init.sql
└── data/                   # 数据目录
    └── flume-source/
```

## 监测指标

| 指标 | 单位 | 说明 |
|------|------|------|
| PM2.5 | μg/m³ | 细颗粒物 |
| PM10 | μg/m³ | 可吸入颗粒物 |
| SO2 | μg/m³ | 二氧化硫 |
| NO2 | μg/m³ | 二氧化氮 |
| CO | mg/m³ | 一氧化碳 |
| O3 | μg/m³ | 臭氧 |
| AQI | - | 空气质量指数 |

## 空气质量等级

| AQI范围 | 等级 | 颜色 |
|---------|------|------|
| 0-50 | 优 | 绿色 |
| 51-100 | 良 | 黄色 |
| 101-150 | 轻度污染 | 橙色 |
| 151-200 | 中度污染 | 红色 |
| 201-300 | 重度污染 | 紫色 |
| >300 | 严重污染 | 褐红色 |

## 常用命令

```bash
# 查看所有服务状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f flask-app

# 重启服务
docker-compose restart flask-app

# 停止所有服务
docker-compose down

# 停止并删除数据
docker-compose down -v
```

## 注意事项

1. 首次启动需要下载Docker镜像，可能需要较长时间
2. 确保端口5000、8080、9870、9000、3306等未被占用
3. 系统启动后需要等待约30秒让所有服务就绪
4. 数据模拟器会自动生成测试数据

## 技术栈

- **数据采集**: Apache Flume
- **消息队列**: Apache Kafka
- **分布式存储**: Hadoop HDFS
- **数据仓库**: Apache Hive
- **实时计算**: Apache Spark Streaming
- **机器学习**: TensorFlow (LSTM), Statsmodels (ARIMA)
- **Web框架**: Flask
- **数据可视化**: ECharts
- **数据库**: MySQL, Redis
- **容器化**: Docker, Docker Compose

---

本科课程设计项目 © 2024
