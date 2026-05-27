"""
空气质量预测模块
使用LSTM和ARIMA模型预测未来24小时空气质量
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import pickle
import os

# TensorFlow/Keras for LSTM
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    from tensorflow.keras.callbacks import EarlyStopping
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("TensorFlow not available, LSTM model will be disabled")

# Statsmodels for ARIMA
try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.stattools import adfuller
    STATSMODELS_AVAILABLE = True
except ImportError:
    STATSMODELS_AVAILABLE = False
    print("Statsmodels not available, ARIMA model will be disabled")

from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error

class AirQualityPredictor:
    """空气质量预测器"""
    
    def __init__(self, model_dir="/ml-models"):
        self.model_dir = model_dir
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.lstm_model = None
        self.sequence_length = 24  # 使用过去24小时数据
        self.prediction_hours = 24  # 预测未来24小时
        
        os.makedirs(model_dir, exist_ok=True)
    
    def prepare_lstm_data(self, data, target_col='aqi'):
        """准备LSTM训练数据"""
        values = data[target_col].values.reshape(-1, 1)
        scaled_values = self.scaler.fit_transform(values)
        
        X, y = [], []
        for i in range(self.sequence_length, len(scaled_values)):
            X.append(scaled_values[i-self.sequence_length:i, 0])
            y.append(scaled_values[i, 0])
        
        X, y = np.array(X), np.array(y)
        X = np.reshape(X, (X.shape[0], X.shape[1], 1))
        
        return X, y
    
    def build_lstm_model(self):
        """构建LSTM模型"""
        if not TENSORFLOW_AVAILABLE:
            raise ImportError("TensorFlow is required for LSTM model")
        
        model = Sequential([
            LSTM(units=50, return_sequences=True, input_shape=(self.sequence_length, 1)),
            Dropout(0.2),
            LSTM(units=50, return_sequences=True),
            Dropout(0.2),
            LSTM(units=50),
            Dropout(0.2),
            Dense(units=1)
        ])
        
        model.compile(optimizer='adam', loss='mean_squared_error')
        return model
    
    def train_lstm(self, data, target_col='aqi', epochs=50, batch_size=32):
        """训练LSTM模型"""
        if not TENSORFLOW_AVAILABLE:
            print("TensorFlow not available, skipping LSTM training")
            return None
        
        X, y = self.prepare_lstm_data(data, target_col)
        
        # 划分训练集和测试集
        train_size = int(len(X) * 0.8)
        X_train, X_test = X[:train_size], X[train_size:]
        y_train, y_test = y[:train_size], y[train_size:]
        
        # 构建和训练模型
        self.lstm_model = self.build_lstm_model()
        
        early_stopping = EarlyStopping(
            monitor='val_loss',
            patience=5,
            restore_best_weights=True
        )
        
        history = self.lstm_model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_data=(X_test, y_test),
            callbacks=[early_stopping],
            verbose=1
        )
        
        # 评估模型
        predictions = self.lstm_model.predict(X_test)
        predictions = self.scaler.inverse_transform(predictions)
        y_test_actual = self.scaler.inverse_transform(y_test.reshape(-1, 1))
        
        rmse = np.sqrt(mean_squared_error(y_test_actual, predictions))
        mae = mean_absolute_error(y_test_actual, predictions)
        
        print(f"LSTM Model - RMSE: {rmse:.2f}, MAE: {mae:.2f}")
        
        # 保存模型
        model_path = os.path.join(self.model_dir, 'lstm_model.h5')
        self.lstm_model.save(model_path)
        
        # 保存scaler
        scaler_path = os.path.join(self.model_dir, 'scaler.pkl')
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        
        return history
    
    def predict_lstm(self, recent_data, hours=24):
        """使用LSTM预测未来空气质量"""
        if not TENSORFLOW_AVAILABLE or self.lstm_model is None:
            # 加载模型
            model_path = os.path.join(self.model_dir, 'lstm_model.h5')
            if os.path.exists(model_path):
                self.lstm_model = load_model(model_path)
            else:
                raise ValueError("LSTM model not found. Please train the model first.")
        
        # 加载scaler
        scaler_path = os.path.join(self.model_dir, 'scaler.pkl')
        if os.path.exists(scaler_path):
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
        
        # 准备输入数据
        values = recent_data[-self.sequence_length:].reshape(-1, 1)
        scaled_values = self.scaler.transform(values)
        
        predictions = []
        current_sequence = scaled_values.copy()
        
        for _ in range(hours):
            X = current_sequence[-self.sequence_length:].reshape(1, self.sequence_length, 1)
            pred = self.lstm_model.predict(X, verbose=0)
            predictions.append(pred[0, 0])
            current_sequence = np.append(current_sequence, pred)
        
        # 反归一化
        predictions = np.array(predictions).reshape(-1, 1)
        predictions = self.scaler.inverse_transform(predictions)
        
        return predictions.flatten()
    
    def train_arima(self, data, target_col='aqi', order=(5, 1, 0)):
        """训练ARIMA模型"""
        if not STATSMODELS_AVAILABLE:
            print("Statsmodels not available, skipping ARIMA training")
            return None
        
        values = data[target_col].values
        
        # 检验平稳性
        result = adfuller(values)
        print(f'ADF Statistic: {result[0]}')
        print(f'p-value: {result[1]}')
        
        # 训练ARIMA模型
        model = ARIMA(values, order=order)
        model_fit = model.fit()
        
        print(model_fit.summary())
        
        # 保存模型
        model_path = os.path.join(self.model_dir, 'arima_model.pkl')
        with open(model_path, 'wb') as f:
            pickle.dump(model_fit, f)
        
        return model_fit
    
    def predict_arima(self, hours=24):
        """使用ARIMA预测未来空气质量"""
        model_path = os.path.join(self.model_dir, 'arima_model.pkl')
        
        if not os.path.exists(model_path):
            raise ValueError("ARIMA model not found. Please train the model first.")
        
        with open(model_path, 'rb') as f:
            model_fit = pickle.load(f)
        
        predictions = model_fit.forecast(steps=hours)
        return predictions
    
    def ensemble_predict(self, recent_data, hours=24):
        """集成预测 - 结合LSTM和ARIMA"""
        predictions = {}
        
        # LSTM预测
        try:
            lstm_pred = self.predict_lstm(recent_data, hours)
            predictions['lstm'] = lstm_pred
        except Exception as e:
            print(f"LSTM prediction failed: {e}")
        
        # ARIMA预测
        try:
            arima_pred = self.predict_arima(hours)
            predictions['arima'] = arima_pred
        except Exception as e:
            print(f"ARIMA prediction failed: {e}")
        
        # 加权平均（LSTM权重0.6，ARIMA权重0.4）
        if 'lstm' in predictions and 'arima' in predictions:
            ensemble_pred = 0.6 * predictions['lstm'] + 0.4 * predictions['arima']
            predictions['ensemble'] = ensemble_pred
        elif 'lstm' in predictions:
            predictions['ensemble'] = predictions['lstm']
        elif 'arima' in predictions:
            predictions['ensemble'] = predictions['arima']
        
        return predictions
    
    def get_quality_level(self, aqi):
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
    
    def format_predictions(self, predictions, start_time=None):
        """格式化预测结果"""
        if start_time is None:
            start_time = datetime.now()
        
        results = []
        pred_values = predictions.get('ensemble', predictions.get('lstm', predictions.get('arima', [])))
        
        for i, aqi in enumerate(pred_values):
            target_time = start_time + timedelta(hours=i+1)
            results.append({
                'target_time': target_time.strftime('%Y-%m-%d %H:%M:%S'),
                'predicted_aqi': int(max(0, aqi)),
                'predicted_level': self.get_quality_level(aqi),
                'confidence': 0.85 - (i * 0.02)  # 置信度随时间递减
            })
        
        return results


def generate_sample_data(days=30):
    """生成示例训练数据"""
    np.random.seed(42)
    
    hours = days * 24
    base_aqi = 80
    
    # 添加日周期和随机波动
    time_index = np.arange(hours)
    daily_pattern = 20 * np.sin(2 * np.pi * time_index / 24)
    weekly_pattern = 10 * np.sin(2 * np.pi * time_index / (24 * 7))
    noise = np.random.normal(0, 15, hours)
    
    aqi_values = base_aqi + daily_pattern + weekly_pattern + noise
    aqi_values = np.clip(aqi_values, 10, 300)
    
    dates = pd.date_range(start='2024-01-01', periods=hours, freq='H')
    
    df = pd.DataFrame({
        'record_time': dates,
        'aqi': aqi_values,
        'pm25': aqi_values * 0.5 + np.random.normal(0, 5, hours),
        'pm10': aqi_values * 0.7 + np.random.normal(0, 8, hours)
    })
    
    return df


if __name__ == "__main__":
    # 生成示例数据
    print("Generating sample data...")
    data = generate_sample_data(days=60)
    
    # 创建预测器
    predictor = AirQualityPredictor()
    
    # 训练LSTM模型
    if TENSORFLOW_AVAILABLE:
        print("\nTraining LSTM model...")
        predictor.train_lstm(data, epochs=20)
    
    # 训练ARIMA模型
    if STATSMODELS_AVAILABLE:
        print("\nTraining ARIMA model...")
        predictor.train_arima(data)
    
    # 进行预测
    print("\nMaking predictions...")
    recent_data = data['aqi'].values[-24:]
    predictions = predictor.ensemble_predict(recent_data, hours=24)
    
    # 格式化输出
    results = predictor.format_predictions(predictions)
    print("\nPrediction Results:")
    for r in results[:5]:
        print(f"  {r['target_time']}: AQI={r['predicted_aqi']}, Level={r['predicted_level']}")
