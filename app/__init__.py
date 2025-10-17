from flask import Flask
from config import config
from .extensions import db, migrate
from celery import Celery

def make_celery(app):
    """Create and configure Celery with Flask app context support."""
    celery = Celery(
        app.import_name,
        backend=app.config['CELERY_RESULT_BACKEND'],
        broker=app.config['CELERY_BROKER_URL']
    )
    celery.conf.update(app.config)

    class ContextTask(celery.Task):
        """Custom Celery task to run within Flask app context."""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery

def create_app(config_name):
    """Application factory to initialize Flask app and extensions."""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    # Initialize Celery for asynchronous tasks
    celery = make_celery(app)

    # Import models to register database tables
    from . import models

    # Initialize Flask extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Register API blueprints
    from .api.models_api import bp as models_api_bp
    app.register_blueprint(models_api_bp, url_prefix='/api/v1/models')

    @app.route('/health')
    def health_check():
        """Health check endpoint for service monitoring."""
        return "OK"

    return app, celery