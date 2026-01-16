# 死了么 - 独居安全监测PWA应用

专为独居人士设计的日常签到安全监测应用，系统会自动监测签到状态，在用户长期未签到时发送预警邮件。

## 功能特性

- 🎯 **每日签到**：醒目的大按钮，一键完成每日签到
- 📧 **邮件预警**：连续N天未签到自动发送预警邮件（可配置）
- 👤 **用户设置**：自定义昵称和接收预警的邮箱地址
- 📊 **签到统计**：查看连续签到天数、总签到次数等数据
- 📅 **历史记录**：完整的签到和预警发送记录
- 📱 **PWA支持**：支持离线使用，可安装到桌面

## 技术栈

- **后端**：Flask + SQLAlchemy + APScheduler
- **数据库**：SQLite
- **前端**：原生JavaScript + HTML5 + CSS3
- **PWA**：Service Worker + Manifest

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 到 `.env` 并配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填写你的SMTP邮件配置：

```env
FLASK_SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///deadornot.db
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@gmail.com
MAX_MISSING_DAYS=7
```

### 3. 生成应用图标（可选）

```bash
pip install Pillow
python create_icons.py
```

### 4. 启动应用

```bash
python app.py
```

应用将在 `http://localhost:5000` 启动

## SMTP配置说明

### Gmail配置

1. 启用两步验证
2. 生成应用专用密码：Google账户 → 安全 → 应用专用密码
3. 使用应用专用密码作为 `SMTP_PASSWORD`

```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

### QQ邮箱配置

```env
SMTP_SERVER=smtp.qq.com
SMTP_PORT=587
SMTP_USERNAME=your-email@qq.com
SMTP_PASSWORD=your-authorization-code
```

### 163邮箱配置

```env
SMTP_SERVER=smtp.163.com
SMTP_PORT=465
SMTP_USERNAME=your-email@163.com
SMTP_PASSWORD=your-authorization-code
```

## API接口

### 用户相关

- `GET /api/user` - 获取用户信息
- `PUT /api/user` - 更新用户信息
- `POST /api/user/verify-email` - 验证邮箱（发送测试邮件）

### 签到相关

- `POST /api/checkin` - 执行签到
- `GET /api/checkin/history?limit=30` - 获取签到历史

### 统计相关

- `GET /api/stats` - 获取统计数据

### 预警相关

- `GET /api/alerts?limit=30` - 获取预警记录
- `GET /api/settings` - 获取系统设置

## 数据库结构

### User（用户表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| nickname | String | 昵称 |
| email | String | 邮箱地址 |
| email_verified | Boolean | 邮箱是否验证 |
| created_at | DateTime | 创建时间 |

### Checkin（签到表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| user_id | Integer | 用户ID（外键） |
| timestamp | DateTime | 签到时间 |

### Alert（预警记录表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| user_id | Integer | 用户ID（外键） |
| sent_at | DateTime | 发送时间 |
| missing_days | Integer | 未签到天数 |
| success | Boolean | 是否发送成功 |

## PWA安装

1. 使用 Chrome/Safari/Edge 浏览器访问应用
2. 浏览器地址栏会出现"安装"按钮
3. 点击安装即可将应用添加到桌面或主屏幕

## 定时任务

系统使用 APScheduler 每天早上 9:00 自动检查所有用户的签到状态，如果发现用户连续 N 天未签到（默认为 7 天），系统会自动向预设的邮箱地址发送预警邮件。

## 安全建议

1. 不要在 `.env` 文件中使用默认的密钥
2. 在生产环境中使用强密码
3. 定期备份数据库文件
4. 建议将应用部署在受信任的环境中

## 注意事项

- 确保服务器能够访问SMTP服务器
- 每次修改邮箱后需要重新验证
- 预警邮件每天最多发送一次
- 建议每天固定时间进行签到以养成习惯

## License

MIT
