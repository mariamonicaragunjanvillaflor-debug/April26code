from flask import Flask, request, jsonify, render_template
import joblib
from dataclasses import dataclass
import pandas as pd
from flask_mail import Mail, Message
from flask_cors import CORS
import os
import time
import numpy as np
from datetime import datetime
from collections import deque
import threading

# ----------------------
# Flask Setup
# ----------------------
app = Flask(__name__,
            template_folder='templates',
            static_folder='static')
CORS(app)

# ----------------------
# Email Config
# ----------------------
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'breaker.monitor.system@gmail.com'
app.config['MAIL_PASSWORD'] = 'YOUR_APP_PASSWORD_HERE'
app.config['MAIL_DEFAULT_SENDER'] = 'breaker.monitor.system@gmail.com'

mail = Mail(app)

# ----------------------
# Load Models
# ----------------------
hotspot_model = joblib.load("ml/hotspot_model.pkl") if os.path.exists("ml/hotspot_model.pkl") else None
overload_model = joblib.load("ml/overload_model.pkl") if os.path.exists("ml/overload_model.pkl") else None

# ----------------------
# Sensor Class
# ----------------------
@dataclass
class SensorReading:
    ambient_temp_c: float
    temperature_c: float
    temperature_rise_c: float
    current_a: float

# ----------------------
# STREAMING BUFFERS
# ----------------------
N_LAGS = 15
temp_buffer = deque(maxlen=N_LAGS)
current_buffer = deque(maxlen=N_LAGS)

# ----------------------
# FEATURE ENGINEERING
# ----------------------
def compute_slopes():
    if len(temp_buffer) < 2:
        return 0.0, 0.0

    elapsed = len(temp_buffer) - 1
    if elapsed == 0:
        return 0.0, 0.0

    thermal_delta = temp_buffer[-1] - temp_buffer[0]
    current_delta = current_buffer[-1] - current_buffer[0]

    return (thermal_delta / elapsed) * 5.0, (current_delta / elapsed) * 5.0


def build_features(reading):
    temp_buffer.append(reading.temperature_c)
    current_buffer.append(reading.current_a)

    thermal_slope, current_slope = compute_slopes()

    temp_list = list(temp_buffer)
    current_list = list(current_buffer)

    # ----------------------
    # SAFE LAGS (FIXED)
    # ----------------------
    def safe_lag(lst, i, fallback):
        return lst[-i] if len(lst) >= i else fallback

    temp_lags = [safe_lag(temp_list, i+1, reading.temperature_c) for i in range(9)]
    current_lags = [safe_lag(current_list, i+1, reading.current_a) for i in range(9)]

    # ----------------------
    # DERIVED FEATURES
    # ----------------------
    thermal_memory = temp_lags[0]*0.5 + temp_lags[1]*0.3 + temp_lags[2]*0.2

    temp_avg_3 = np.mean(temp_list[-3:]) if len(temp_list) >= 3 else reading.temperature_c
    current_avg_3 = np.mean(current_list[-3:]) if len(current_list) >= 3 else reading.current_a

    temp_acceleration = 0.0
    if len(temp_list) >= 3:
        temp_acceleration = (temp_list[-1]-temp_list[-2]) - (temp_list[-2]-temp_list[-3])

    temp_trend = temp_list[-1] - temp_list[-4] if len(temp_list) >= 4 else 0.0
    current_trend = current_list[-1] - current_list[-4] if len(current_list) >= 4 else 0.0

    temp_trend_long = temp_list[-1] - temp_list[-8] if len(temp_list) >= 8 else 0.0

    # ----------------------
    # FINAL FEATURE SET
    # ----------------------
    features = {
        "ambient_temp_c": reading.ambient_temp_c,
        "temperature_c": reading.temperature_c,
        "temperature_rise_c": reading.temperature_rise_c,
        "current_a": reading.current_a,

        "current_squared": reading.current_a ** 2,
        "power_loss": (reading.current_a ** 2) * 0.01,
        "thermal_stress": reading.temperature_rise_c * reading.current_a,

        "thermal_slope_c_per_5s": thermal_slope,
        "current_slope_a_per_5s": current_slope,

        "thermal_memory": thermal_memory,
        "temp_avg_3": temp_avg_3,
        "current_avg_3": current_avg_3,
        "temp_acceleration": temp_acceleration,
        "temp_trend": temp_trend,
        "current_trend": current_trend,
        "temp_trend_long": temp_trend_long,
    }

    for i in range(9):
        features[f"temp_lag_{i+1}"] = temp_lags[i]
        features[f"current_lag_{i+1}"] = current_lags[i]

    return pd.DataFrame([features])

# ----------------------
# PREDICTION (FIXED WARM-UP ISSUE)
# ----------------------
def predict_risk(reading):

    # 🔥 WARM-UP FIX (IMPORTANT)
    if len(temp_buffer) < 10:
        return {
            "hotspot_flag": 0,
            "overload_flag": 0,
            "hotspot_prob": 0.0,
            "overload_prob": 0.0,
            "status": "warming_up"
        }

    try:
        x = build_features(reading)

        hotspot_prob = float(hotspot_model.predict_proba(x)[0, 1])
        overload_prob = float(overload_model.predict_proba(x)[0, 1])

        return {
            "hotspot_flag": int(hotspot_prob >= 0.60),
            "overload_flag": int(overload_prob >= 0.50),
            "hotspot_prob": hotspot_prob,
            "overload_prob": overload_prob
        }

    except Exception as e:
        print("Prediction error:", e)
        return {
            "hotspot_flag": 0,
            "overload_flag": 0,
            "hotspot_prob": 0.0,
            "overload_prob": 0.0
        }

# ----------------------
# ASYNC EMAIL (NO FREEZE FIX)
# ----------------------
def send_email_async(msg):
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            print("Email error:", e)


def send_email(reading, risk, alert_type):
    recipients = [
        "yuriolynx@gmail.com",
        "gwenlykapergis@gmail.com",
        "janelledelasoledad@gmail.com",
        "mercymicadespabiladeras@gmail.com"
    ]

    subject = "Breaker Alert"

    if alert_type == "overheating":
        subject = "🔥 CRITICAL OVERHEATING ALERT"
    else:
        subject = "⚠️ PREVENTION ALERT"

    body = f"""
Temperature: {reading.temperature_c}
Current: {reading.current_a}
Hotspot: {risk['hotspot_prob']*100:.1f}%
Overload: {risk['overload_prob']*100:.1f}%
Time: {datetime.now()}
"""

    msg = Message(
        subject=subject,
        sender=app.config['MAIL_USERNAME'],
        recipients=[],
        bcc=recipients
    )
    msg.body = body

    # 🔥 NON-BLOCKING EMAIL
    threading.Thread(target=send_email_async, args=(msg,)).start()

    return True

# ----------------------
# ALERT CONTROL
# ----------------------
last_alert_time = {}
ALERT_COOLDOWN = 300


def should_send(alert_type):
    now = time.time()
    if alert_type in last_alert_time:
        if now - last_alert_time[alert_type] < ALERT_COOLDOWN:
            return False
    last_alert_time[alert_type] = now
    return True

# ----------------------
# ROUTES
# ----------------------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/check-alert", methods=["POST"])
def check_alert():

    data = request.json

    reading = SensorReading(
        ambient_temp_c=float(data.get("ambient_temp_c", 25)),
        temperature_c=float(data["temperature"]),
        temperature_rise_c=float(data["temperature"]) - float(data.get("ambient_temp_c", 25)),
        current_a=float(data["current"])
    )

    risk = predict_risk(reading)

    alert_sent = False
    messages = []

    if reading.temperature_c > 75 or risk["hotspot_flag"]:
        if should_send("overheating"):
            alert_sent = send_email(reading, risk, "overheating")
            messages.append("Overheating alert triggered")

    elif reading.temperature_c > 48 or risk["overload_flag"]:
        if should_send("prevention"):
            alert_sent = send_email(reading, risk, "prevention")
            messages.append("Prevention alert triggered")

    return jsonify({
        "success": True,
        "alert_sent": alert_sent,
        "messages": messages,
        "risk": risk
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "hotspot_model": hotspot_model is not None,
        "overload_model": overload_model is not None
    })


# ----------------------
# RUN SERVER
# ----------------------
if __name__ == "__main__":
    print("Server running at http://127.0.0.1:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)