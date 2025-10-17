import os
from dotenv import load_dotenv
from app import create_app

# 加载 .env 文件中的环境变量
dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path)

# 验证关键环境变量
required_vars = ['SECRET_KEY', 'DEV_DATABASE_URL']
for var in required_vars:
    if not os.getenv(var):
        raise ValueError(f"缺少环境变量: {var}")

# 获取配置名称，默认为开发环境
config_name = os.getenv('FLASK_CONFIG', 'development')

# 创建 Flask 应用和 Celery 实例
app, celery = create_app(config_name)

if __name__ == '__main__':
    # 获取端口，默认为 5000
    port = int(os.getenv('PORT', 5000))

    # 启动 Flask 开发服务器，监听所有网络接口
    app.run(host='0.0.0.0', port=port)