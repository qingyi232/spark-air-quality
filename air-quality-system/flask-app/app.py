"""
空气质量监测数据分析与预测系统 - Flask Web应用
"""

from flask import Flask, render_template, jsonify, request, send_file, redirect, url_for, flash
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
import os
import json
import time
import redis
import pandas as pd
from io import BytesIO

app = Flask(__name__)
app.config['SECRET_KEY'] = 'air-quality-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = f"mysql+pymysql://{os.environ.get('MYSQL_USER', 'airuser')}:{os.environ.get('MYSQL_PASSWORD', 'airpass123')}@{os.environ.get('MYSQL_HOST', 'mysql')}/{os.environ.get('MYSQL_DB', 'air_quality')}?charset=utf8mb4"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 300,
    'pool_pre_ping': True,
}
app.config['JSON_AS_ASCII'] = False

CORS(app)
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Redis连接
try:
    redis_client = redis.Redis(
        host=os.environ.get('REDIS_HOST', 'redis'),
        port=6379,
        decode_responses=True
    )
except:
    redis_client = None

# 数据库模型
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='public')
    email = db.Column(db.String(100))

class MonitoringStation(db.Model):
    __tablename__ = 'monitoring_stations'
    id = db.Column(db.Integer, primary_key=True)
    station_code = db.Column(db.String(20), unique=True)
    station_name = db.Column(db.String(100))
    city = db.Column(db.String(50))
    district = db.Column(db.String(50))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    status = db.Column(db.String(20), default='active')

class RealtimeAirQuality(db.Model):
    __tablename__ = 'realtime_air_quality'
    id = db.Column(db.BigInteger, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_stations.id'))
    record_time = db.Column(db.DateTime)
    pm25 = db.Column(db.Float)
    pm10 = db.Column(db.Float)
    so2 = db.Column(db.Float)
    no2 = db.Column(db.Float)
    co = db.Column(db.Float)
    o3 = db.Column(db.Float)
    aqi = db.Column(db.Integer)
    quality_level = db.Column(db.String(20))
    primary_pollutant = db.Column(db.String(20))
    station = db.relationship('MonitoringStation', backref='air_quality_data')

class DailyAirQuality(db.Model):
    __tablename__ = 'daily_air_quality'
    id = db.Column(db.BigInteger, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_stations.id'))
    record_date = db.Column(db.Date)
    avg_pm25 = db.Column(db.Float)
    avg_pm10 = db.Column(db.Float)
    avg_so2 = db.Column(db.Float)
    avg_no2 = db.Column(db.Float)
    avg_co = db.Column(db.Float)
    avg_o3 = db.Column(db.Float)
    max_aqi = db.Column(db.Integer)
    min_aqi = db.Column(db.Integer)
    avg_aqi = db.Column(db.Float)
    quality_level = db.Column(db.String(20))

class PredictionResult(db.Model):
    __tablename__ = 'prediction_results'
    id = db.Column(db.BigInteger, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_stations.id'))
    prediction_time = db.Column(db.DateTime)
    target_time = db.Column(db.DateTime)
    predicted_pm25 = db.Column(db.Float)
    predicted_pm10 = db.Column(db.Float)
    predicted_aqi = db.Column(db.Integer)
    predicted_level = db.Column(db.String(20))
    model_type = db.Column(db.String(50))
    confidence = db.Column(db.Float)

class AlertRecord(db.Model):
    __tablename__ = 'alert_records'
    id = db.Column(db.BigInteger, primary_key=True)
    station_id = db.Column(db.Integer, db.ForeignKey('monitoring_stations.id'))
    alert_time = db.Column(db.DateTime)
    alert_type = db.Column(db.String(20))
    alert_level = db.Column(db.String(20))
    pollutant = db.Column(db.String(20))
    current_value = db.Column(db.Float)
    threshold_value = db.Column(db.Float)
    message = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)
    station = db.relationship('MonitoringStation', backref='alerts')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 路由 - 页面
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('用户名或密码错误')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/realtime')
def realtime():
    return render_template('realtime.html')

@app.route('/prediction')
def prediction():
    return render_template('prediction.html')

@app.route('/history')
def history():
    return render_template('history.html')

@app.route('/alerts')
def alerts():
    return render_template('alerts.html')

@app.route('/export')
def export_page():
    return render_template('export.html')

# API路由
@app.route('/api/stations')
def get_stations():
    """获取所有监测站点"""
    stations = MonitoringStation.query.filter_by(status='active').all()
    return jsonify([{
        'id': s.id,
        'code': s.station_code,
        'name': s.station_name,
        'city': s.city,
        'district': s.district,
        'latitude': s.latitude,
        'longitude': s.longitude
    } for s in stations])

@app.route('/api/realtime')
def get_realtime_data():
    """获取实时空气质量数据"""
    station_id = request.args.get('station_id', type=int)
    city = request.args.get('city')
    
    query = db.session.query(
        RealtimeAirQuality, MonitoringStation
    ).join(MonitoringStation)
    
    if station_id:
        query = query.filter(RealtimeAirQuality.station_id == station_id)
    if city:
        query = query.filter(MonitoringStation.city == city)
    
    # 获取每个站点最新的数据
    subquery = db.session.query(
        RealtimeAirQuality.station_id,
        db.func.max(RealtimeAirQuality.record_time).label('max_time')
    ).group_by(RealtimeAirQuality.station_id).subquery()
    
    query = query.join(
        subquery,
        db.and_(
            RealtimeAirQuality.station_id == subquery.c.station_id,
            RealtimeAirQuality.record_time == subquery.c.max_time
        )
    )
    
    results = query.all()
    
    return jsonify([{
        'station_id': r.RealtimeAirQuality.station_id,
        'station_name': r.MonitoringStation.station_name,
        'city': r.MonitoringStation.city,
        'record_time': r.RealtimeAirQuality.record_time.strftime('%Y-%m-%d %H:%M:%S') if r.RealtimeAirQuality.record_time else None,
        'pm25': r.RealtimeAirQuality.pm25,
        'pm10': r.RealtimeAirQuality.pm10,
        'so2': r.RealtimeAirQuality.so2,
        'no2': r.RealtimeAirQuality.no2,
        'co': r.RealtimeAirQuality.co,
        'o3': r.RealtimeAirQuality.o3,
        'aqi': r.RealtimeAirQuality.aqi,
        'quality_level': r.RealtimeAirQuality.quality_level,
        'primary_pollutant': r.RealtimeAirQuality.primary_pollutant
    } for r in results])

@app.route('/api/realtime/trend')
def get_realtime_trend():
    """获取实时趋势数据（最近24小时）"""
    station_id = request.args.get('station_id', type=int)
    hours = request.args.get('hours', 24, type=int)
    
    start_time = datetime.now() - timedelta(hours=hours)
    
    query = RealtimeAirQuality.query.filter(
        RealtimeAirQuality.record_time >= start_time
    )
    
    if station_id:
        query = query.filter(RealtimeAirQuality.station_id == station_id)
    
    data = query.order_by(RealtimeAirQuality.record_time).all()
    
    return jsonify([{
        'record_time': d.record_time.strftime('%Y-%m-%d %H:%M:%S'),
        'pm25': d.pm25,
        'pm10': d.pm10,
        'aqi': d.aqi
    } for d in data])

@app.route('/api/history')
def get_history_data():
    """获取历史数据"""
    station_id = request.args.get('station_id', type=int)
    city = request.args.get('city')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = db.session.query(
        DailyAirQuality, MonitoringStation
    ).join(MonitoringStation)
    
    if station_id:
        query = query.filter(DailyAirQuality.station_id == station_id)
    if city:
        query = query.filter(MonitoringStation.city == city)
    if start_date:
        query = query.filter(DailyAirQuality.record_date >= start_date)
    if end_date:
        query = query.filter(DailyAirQuality.record_date <= end_date)
    
    data = query.order_by(DailyAirQuality.record_date.desc()).limit(365).all()
    
    return jsonify([{
        'station_id': d.DailyAirQuality.station_id,
        'station_name': d.MonitoringStation.station_name,
        'city': d.MonitoringStation.city,
        'record_date': d.DailyAirQuality.record_date.strftime('%Y-%m-%d'),
        'avg_pm25': d.DailyAirQuality.avg_pm25,
        'avg_pm10': d.DailyAirQuality.avg_pm10,
        'avg_aqi': d.DailyAirQuality.avg_aqi,
        'max_aqi': d.DailyAirQuality.max_aqi,
        'min_aqi': d.DailyAirQuality.min_aqi,
        'quality_level': d.DailyAirQuality.quality_level
    } for d in data])

@app.route('/api/prediction')
def get_prediction():
    """获取预测数据"""
    station_id = request.args.get('station_id', type=int)
    
    query = PredictionResult.query.filter(
        PredictionResult.target_time >= datetime.now()
    )
    
    if station_id:
        query = query.filter(PredictionResult.station_id == station_id)
    
    data = query.order_by(PredictionResult.target_time).limit(24).all()
    
    return jsonify([{
        'station_id': d.station_id,
        'prediction_time': d.prediction_time.strftime('%Y-%m-%d %H:%M:%S'),
        'target_time': d.target_time.strftime('%Y-%m-%d %H:%M:%S'),
        'predicted_aqi': d.predicted_aqi,
        'predicted_level': d.predicted_level,
        'predicted_pm25': d.predicted_pm25,
        'model_type': d.model_type,
        'confidence': d.confidence
    } for d in data])

@app.route('/api/alerts')
def get_alerts():
    """获取预警记录"""
    station_id = request.args.get('station_id', type=int)
    alert_level = request.args.get('level')
    is_read = request.args.get('is_read')
    
    query = db.session.query(
        AlertRecord, MonitoringStation
    ).join(MonitoringStation)
    
    if station_id:
        query = query.filter(AlertRecord.station_id == station_id)
    if alert_level:
        query = query.filter(AlertRecord.alert_level == alert_level)
    if is_read is not None:
        query = query.filter(AlertRecord.is_read == (is_read == 'true'))
    
    data = query.order_by(AlertRecord.alert_time.desc()).limit(100).all()
    
    return jsonify([{
        'id': d.AlertRecord.id,
        'station_id': d.AlertRecord.station_id,
        'station_name': d.MonitoringStation.station_name,
        'city': d.MonitoringStation.city,
        'alert_time': d.AlertRecord.alert_time.strftime('%Y-%m-%d %H:%M:%S'),
        'alert_type': d.AlertRecord.alert_type,
        'alert_level': d.AlertRecord.alert_level,
        'pollutant': d.AlertRecord.pollutant,
        'current_value': d.AlertRecord.current_value,
        'threshold_value': d.AlertRecord.threshold_value,
        'message': d.AlertRecord.message,
        'is_read': d.AlertRecord.is_read
    } for d in data])

@app.route('/api/alerts/<int:alert_id>/read', methods=['POST'])
def mark_alert_read(alert_id):
    """标记预警为已读"""
    alert = AlertRecord.query.get_or_404(alert_id)
    alert.is_read = True
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/prediction/generate', methods=['POST'])
def trigger_prediction():
    """手动触发预测生成"""
    try:
        run_prediction_task()
        return jsonify({
            'success': True,
            'message': '预测任务已启动，请稍后刷新页面查看结果'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'预测任务启动失败: {str(e)}'
        }), 500

@app.route('/api/statistics')
def get_statistics():
    """获取统计数据"""
    # 城市AQI排名
    city_ranking = db.session.query(
        MonitoringStation.city,
        db.func.avg(RealtimeAirQuality.aqi).label('avg_aqi')
    ).join(RealtimeAirQuality).group_by(
        MonitoringStation.city
    ).order_by(db.func.avg(RealtimeAirQuality.aqi)).all()
    
    # 污染物分布
    pollutant_stats = db.session.query(
        db.func.avg(RealtimeAirQuality.pm25).label('avg_pm25'),
        db.func.avg(RealtimeAirQuality.pm10).label('avg_pm10'),
        db.func.avg(RealtimeAirQuality.so2).label('avg_so2'),
        db.func.avg(RealtimeAirQuality.no2).label('avg_no2'),
        db.func.avg(RealtimeAirQuality.co).label('avg_co'),
        db.func.avg(RealtimeAirQuality.o3).label('avg_o3')
    ).first()
    
    # 空气质量等级分布
    level_distribution = db.session.query(
        RealtimeAirQuality.quality_level,
        db.func.count(RealtimeAirQuality.id).label('count')
    ).group_by(RealtimeAirQuality.quality_level).all()
    
    return jsonify({
        'city_ranking': [{'city': c[0], 'avg_aqi': round(c[1], 2)} for c in city_ranking],
        'pollutant_stats': {
            'pm25': round(pollutant_stats.avg_pm25 or 0, 2),
            'pm10': round(pollutant_stats.avg_pm10 or 0, 2),
            'so2': round(pollutant_stats.avg_so2 or 0, 2),
            'no2': round(pollutant_stats.avg_no2 or 0, 2),
            'co': round(pollutant_stats.avg_co or 0, 2),
            'o3': round(pollutant_stats.avg_o3 or 0, 2)
        },
        'level_distribution': [{'level': l[0], 'count': l[1]} for l in level_distribution]
    })

@app.route('/api/export', methods=['POST'])
def export_data():
    """导出数据"""
    data_type = request.json.get('type', 'realtime')
    file_format = request.json.get('format', 'csv')
    station_id = request.json.get('station_id')
    start_date = request.json.get('start_date')
    end_date = request.json.get('end_date')
    
    # 获取数据
    if data_type == 'realtime':
        query = db.session.query(
            RealtimeAirQuality, MonitoringStation
        ).join(MonitoringStation)
        if station_id:
            query = query.filter(RealtimeAirQuality.station_id == station_id)
        data = query.limit(10000).all()
        
        df = pd.DataFrame([{
            '站点名称': d.MonitoringStation.station_name,
            '城市': d.MonitoringStation.city,
            '记录时间': d.RealtimeAirQuality.record_time,
            'PM2.5': d.RealtimeAirQuality.pm25,
            'PM10': d.RealtimeAirQuality.pm10,
            'SO2': d.RealtimeAirQuality.so2,
            'NO2': d.RealtimeAirQuality.no2,
            'CO': d.RealtimeAirQuality.co,
            'O3': d.RealtimeAirQuality.o3,
            'AQI': d.RealtimeAirQuality.aqi,
            '空气质量等级': d.RealtimeAirQuality.quality_level
        } for d in data])
    
    elif data_type == 'history':
        query = db.session.query(
            DailyAirQuality, MonitoringStation
        ).join(MonitoringStation)
        if station_id:
            query = query.filter(DailyAirQuality.station_id == station_id)
        if start_date:
            query = query.filter(DailyAirQuality.record_date >= start_date)
        if end_date:
            query = query.filter(DailyAirQuality.record_date <= end_date)
        data = query.all()
        
        df = pd.DataFrame([{
            '站点名称': d.MonitoringStation.station_name,
            '城市': d.MonitoringStation.city,
            '日期': d.DailyAirQuality.record_date,
            '平均PM2.5': d.DailyAirQuality.avg_pm25,
            '平均PM10': d.DailyAirQuality.avg_pm10,
            '平均AQI': d.DailyAirQuality.avg_aqi,
            '最高AQI': d.DailyAirQuality.max_aqi,
            '最低AQI': d.DailyAirQuality.min_aqi,
            '空气质量等级': d.DailyAirQuality.quality_level
        } for d in data])
    
    elif data_type == 'prediction':
        query = db.session.query(
            PredictionResult, MonitoringStation
        ).join(MonitoringStation)
        if station_id:
            query = query.filter(PredictionResult.station_id == station_id)
        data = query.order_by(PredictionResult.target_time).limit(1000).all()
        
        df = pd.DataFrame([{
            '站点名称': d.MonitoringStation.station_name,
            '城市': d.MonitoringStation.city,
            '预测生成时间': d.PredictionResult.prediction_time,
            '预测目标时间': d.PredictionResult.target_time,
            '预测AQI': d.PredictionResult.predicted_aqi,
            '预测PM2.5': d.PredictionResult.predicted_pm25,
            '预测等级': d.PredictionResult.predicted_level,
            '模型类型': d.PredictionResult.model_type,
            '置信度': d.PredictionResult.confidence
        } for d in data])
    
    else:
        return jsonify({'error': 'Invalid data type'}), 400
    
    # 生成文件
    output = BytesIO()
    if file_format == 'csv':
        df.to_csv(output, index=False, encoding='utf-8-sig')
        mimetype = 'text/csv'
        filename = f'air_quality_{data_type}_{datetime.now().strftime("%Y%m%d")}.csv'
    else:
        df.to_excel(output, index=False, engine='openpyxl')
        mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        filename = f'air_quality_{data_type}_{datetime.now().strftime("%Y%m%d")}.xlsx'
    
    output.seek(0)
    return send_file(
        output,
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename
    )

# 初始化数据库
def init_db():
    """初始化数据库，包含重试机制"""
    max_retries = 30
    retry_interval = 2
    
    for i in range(max_retries):
        try:
            with app.app_context():
                db.create_all()
                # 创建默认管理员
                if not User.query.filter_by(username='admin').first():
                    admin = User(
                        username='admin',
                        password=generate_password_hash('admin123'),
                        role='admin',
                        email='admin@airquality.com'
                    )
                    db.session.add(admin)
                    db.session.commit()
                    print("Created default admin user: admin/admin123")
                print("Database initialized successfully!")
                return True
        except Exception as e:
            print(f"Database connection attempt {i+1}/{max_retries} failed: {e}")
            if i < max_retries - 1:
                print(f"Retrying in {retry_interval} seconds...")
                time.sleep(retry_interval)
            else:
                print("Failed to connect to database after all retries")
                raise e
    return False

def run_prediction_task():
    """后台任务：生成预测数据"""
    try:
        import subprocess
        print(f"[{datetime.now()}] Running prediction task...")
        result = subprocess.run(
            ['python', '/spark-apps/run_prediction.py'],
            capture_output=True,
            text=True,
            timeout=300
        )
        if result.returncode == 0:
            print(f"[{datetime.now()}] Prediction task completed successfully")
        else:
            print(f"[{datetime.now()}] Prediction task failed: {result.stderr}")
    except Exception as e:
        print(f"[{datetime.now()}] Prediction task error: {e}")

if __name__ == '__main__':
    print("Starting Air Quality Monitoring System...")
    print("Waiting for database to be ready...")
    init_db()
    
    # 启动Kafka消费者线程
    try:
        from kafka_consumer import start_consumer_thread
        print("Starting Kafka consumer thread...")
        start_consumer_thread()
        print("Kafka consumer started successfully!")
    except Exception as e:
        print(f"Warning: Could not start Kafka consumer: {e}")
        print("System will run without real-time data ingestion")
    
    # 启动后台调度器 - 每小时运行一次预测
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        func=run_prediction_task,
        trigger="interval",
        hours=1,
        id='prediction_task',
        name='Generate air quality predictions',
        replace_existing=True
    )
    scheduler.start()
    print("Background scheduler started - predictions will run every hour")
    
    # 首次启动时立即运行一次预测
    try:
        print("Running initial prediction...")
        run_prediction_task()
    except Exception as e:
        print(f"Initial prediction failed: {e}")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    finally:
        scheduler.shutdown()
