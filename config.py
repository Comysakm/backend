import os

# Project root directory for file paths
basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Base configuration for Flask application."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or ValueError('SECRET_KEY must be set in environment')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_RECORD_QUERIES = True
    UPLOAD_FOLDER = os.path.join(basedir, 'Uploads')
    LOG_FOLDER = os.path.join(basedir, 'log')
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

    @staticmethod
    def init_app(app):
        """Initialize app-specific settings, ensuring directories exist."""
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(app.config['LOG_FOLDER'], exist_ok=True)

class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URL',
                                             'mysql+mysqlconnector://root:root@localhost/geological_data_db')

class ProductionConfig(Config):
    """Production environment configuration."""
    SQLALCHEMY_DATABASE_URI = os.environ.get('PROD_DATABASE_URL')
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'max_overflow': 20,
        'pool_timeout': 30
    }

    @classmethod
    def init_app(cls, app):
        """Initialize production-specific settings."""
        Config.init_app(app)
        import logging
        logging.basicConfig(level=logging.WARNING)

# Configuration mapping for create_app
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
    'server_name': ''
}