#!/bin/bash

# 空气质量监测数据分析与预测系统 - 一键启动脚本
# 适用于 Linux/Mac 系统

echo "=========================================="
echo "  空气质量监测数据分析与预测系统"
echo "  一键启动脚本"
echo "=========================================="

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "错误: Docker未安装，请先安装Docker"
    exit 1
fi

# 检查Docker Compose是否安装
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "错误: Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 创建必要的目录
echo "创建数据目录..."
mkdir -p data/flume-source
mkdir -p ml-models

# 停止并删除旧容器（如果存在）
echo "清理旧容器..."
docker-compose down 2>/dev/null

# 构建镜像
echo "构建Docker镜像..."
docker-compose build

# 启动所有服务
echo "启动所有服务..."
docker-compose up -d

# 等待服务启动
echo "等待服务启动..."
sleep 30

# 检查服务状态
echo ""
echo "=========================================="
echo "  服务启动状态"
echo "=========================================="
docker-compose ps

echo ""
echo "=========================================="
echo "  访问地址"
echo "=========================================="
echo "  Web系统:      http://localhost:5000"
echo "  Spark Master: http://localhost:8080"
echo "  HDFS:         http://localhost:9870"
echo "  Hive:         localhost:10000"
echo "=========================================="
echo ""
echo "默认登录账号: admin / admin123"
echo ""
echo "使用 'docker-compose logs -f' 查看日志"
echo "使用 'docker-compose down' 停止所有服务"
