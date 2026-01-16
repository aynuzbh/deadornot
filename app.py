from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
import os
from dotenv import load_dotenv
import re

# 加载环境变量
load_dotenv()

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'default-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///deadornot.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# 数据库模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nickname = db.Column(db.String(50), default='用户')
    email = db.Column(db.String(120), nullable=False)
    email_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    checkins = db.relationship('Checkin', backref='user', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='user', lazy=True, cascade='all, delete-orphan')

class Checkin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    missing_days = db.Column(db.Integer)
    success = db.Column(db.Boolean)

# 数据库初始化
with app.app_context():
    db.create_all()
    # 检查是否有用户，如果没有则创建默认用户
    if not User.query.first():
        default_user = User(
            nickname='用户',
            email='example@email.com'
        )
        db.session.add(default_user)
        db.session.commit()

# SMTP邮件发送函数
def send_alert_email(user_email, user_nickname, missing_days):
    try:
        smtp_server = os.getenv('SMTP_SERVER')
        smtp_port = int(os.getenv('SMTP_PORT', 587))
        smtp_username = os.getenv('SMTP_USERNAME')
        smtp_password = os.getenv('SMTP_PASSWORD')
        smtp_from = os.getenv('SMTP_FROM')

        if not all([smtp_server, smtp_username, smtp_password, smtp_from]):
            print("SMTP配置不完整，无法发送邮件")
            return False

        msg = MIMEMultipart()
        msg['From'] = smtp_from
        msg['To'] = user_email
        msg['Subject'] = Header(f'安全预警：{user_nickname} 已连续 {missing_days} 天未签到', 'utf-8')

        body = f"""
尊敬的联系人：

这是一条来自"死了么"安全监测系统的自动预警邮件。

用户【{user_nickname}】已连续 {missing_days} 天未进行签到。

建议您：
1. 尝试联系用户确认安全状况
2. 必要时联系相关人员或部门
3. 如果情况紧急，请及时采取行动

签到记录：用户最后一次签到时间为 {datetime.now() - timedelta(days=missing_days)}。

此邮件由系统自动发送，请勿回复。
        """
        msg.attach(MIMEText(body, 'plain', 'utf-8'))

        server = smtplib.SMTP(smtp_server, smtp_port, timeout=30)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(smtp_username, smtp_password)
        server.sendmail(smtp_from, [user_email], msg.as_string())
        server.quit()

        print(f"预警邮件已成功发送至 {user_email}")
        return True
    except Exception as e:
        print(f"发送邮件失败: {str(e)}")
        return False

# 检查签到并发送预警
def check_and_send_alerts():
    print(f"开始执行签到检查 - {datetime.now()}")
    max_missing_days = int(os.getenv('MAX_MISSING_DAYS', 7))

    users = User.query.filter_by(email_verified=True).all()
    
    for user in users:
        if not user.email or not user.email_verified:
            continue

        latest_checkin = Checkin.query.filter_by(user_id=user.id).order_by(Checkin.timestamp.desc()).first()
        
        if latest_checkin:
            days_since_last_checkin = (datetime.now() - latest_checkin.timestamp).days
        else:
            # 如果从未签到过，计算从创建用户开始的天数
            days_since_last_checkin = (datetime.now() - user.created_at).days

        if days_since_last_checkin >= max_missing_days:
            # 检查今天是否已经发送过预警
            today = datetime.now().date()
            existing_alert = Alert.query.filter(
                Alert.user_id == user.id,
                Alert.sent_at >= datetime.combine(today, datetime.min.time())
            ).first()

            if not existing_alert:
                print(f"用户 {user.nickname} 已 {days_since_last_checkin} 天未签到，准备发送预警邮件")
                success = send_alert_email(user.email, user.nickname, days_since_last_checkin)
                
                alert = Alert(
                    user_id=user.id,
                    missing_days=days_since_last_checkin,
                    success=success
                )
                db.session.add(alert)
                db.session.commit()

# 定时任务调度器
scheduler = BackgroundScheduler()
scheduler.add_job(check_and_send_alerts, 'cron', hour=9, minute=0)  # 每天9点执行
scheduler.start()

# 路由定义
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/user', methods=['GET'])
def get_user():
    user = User.query.first()
    if user:
        return jsonify({
            'id': user.id,
            'nickname': user.nickname,
            'email': user.email,
            'email_verified': user.email_verified,
            'created_at': user.created_at.isoformat() if user.created_at else None
        })
    return jsonify({'error': '用户不存在'}), 404

@app.route('/api/user', methods=['PUT'])
def update_user():
    user = User.query.first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    data = request.get_json()
    
    if 'nickname' in data:
        user.nickname = data['nickname']
    
    if 'email' in data:
        email = data['email'].strip().lower()
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            return jsonify({'error': '邮箱格式无效'}), 400
        user.email = email
        user.email_verified = False  # 邮箱变更需要重新验证
    
    db.session.commit()
    return jsonify({'success': True, 'user': {
        'id': user.id,
        'nickname': user.nickname,
        'email': user.email,
        'email_verified': user.email_verified
    }})

@app.route('/api/user/verify-email', methods=['POST'])
def verify_email():
    user = User.query.first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    data = request.get_json()
    email = data.get('email', user.email)

    success = send_alert_email(
        email,
        user.nickname,
        0
    )

    if success:
        user.email_verified = True
        db.session.commit()
        return jsonify({'success': True, 'message': '测试邮件发送成功'})
    else:
        return jsonify({'error': '发送测试邮件失败'}), 500

@app.route('/api/checkin', methods=['POST'])
def checkin():
    user = User.query.first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    # 检查今天是否已签到
    today = datetime.now().date()
    existing_checkin = Checkin.query.filter(
        Checkin.user_id == user.id,
        Checkin.timestamp >= datetime.combine(today, datetime.min.time())
    ).first()

    if existing_checkin:
        return jsonify({'success': False, 'message': '今日已签到'})

    checkin = Checkin(user_id=user.id)
    db.session.add(checkin)
    db.session.commit()

    return jsonify({'success': True, 'timestamp': checkin.timestamp.isoformat()})

@app.route('/api/checkin/history', methods=['GET'])
def checkin_history():
    user = User.query.first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    limit = request.args.get('limit', 30, type=int)
    checkins = Checkin.query.filter_by(user_id=user.id).order_by(Checkin.timestamp.desc()).limit(limit).all()
    
    return jsonify({
        'history': [{
            'id': c.id,
            'timestamp': c.timestamp.isoformat()
        } for c in checkins]
    })

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    user = User.query.first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    limit = request.args.get('limit', 30, type=int)
    alerts = Alert.query.filter_by(user_id=user.id).order_by(Alert.sent_at.desc()).limit(limit).all()
    
    return jsonify({
        'alerts': [{
            'id': a.id,
            'sent_at': a.sent_at.isoformat(),
            'missing_days': a.missing_days,
            'success': a.success
        } for a in alerts]
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    user = User.query.first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    # 计算连续签到天数
    checkins = Checkin.query.filter_by(user_id=user.id).order_by(Checkin.timestamp.desc()).all()
    
    consecutive_days = 0
    today = datetime.now().date()
    
    if checkins:
        latest_date = checkins[0].timestamp.date()
        date_diff = (today - latest_date).days
        
        if date_diff == 0:
            consecutive_days = 1
            current_date = today - timedelta(days=1)
            
            for i in range(1, len(checkins) + 1):
                if any(c.timestamp.date() == current_date for c in checkins):
                    consecutive_days += 1
                    current_date -= timedelta(days=1)
                else:
                    break
    
    # 上次签到时间
    last_checkin = checkins[0].isoformat() if checkins else None

    return jsonify({
        'consecutive_days': consecutive_days,
        'last_checkin': last_checkin,
        'total_checkins': len(checkins),
        'email_verified': user.email_verified
    })

@app.route('/api/settings', methods=['GET'])
def get_settings():
    return jsonify({
        'max_missing_days': int(os.getenv('MAX_MISSING_DAYS', 7))
    })

@app.route('/manifest.json')
def manifest():
    from flask import send_from_directory
    return send_from_directory('templates', 'manifest.json')

@app.route('/sw.js')
def service_worker():
    return app.send_static_file('sw.js')



if __name__ == '__main__':
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except KeyboardInterrupt:
        scheduler.shutdown()
