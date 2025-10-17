# app/models/background_task.py

from app.extensions import db
from datetime import datetime, timezone
import nanoid


class BackgroundTask(db.Model):
    __tablename__ = 'background_tasks'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.String(50), unique=True, nullable=False, default=lambda: nanoid.generate(), index=True)
    task_type = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='PENDING')
    source_file_id = db.Column(db.String(50), db.ForeignKey('model_files.file_id'), nullable=False)
    result_file_id = db.Column(db.String(50), db.ForeignKey('model_files.file_id'), nullable=True)
    error_message = db.Column(db.Text)
    created_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    completed_time = db.Column(db.DateTime)

    # --- 关系定义 ---
    source_file = db.relationship('ModelFile', foreign_keys=[source_file_id])
    result_file = db.relationship('ModelFile', foreign_keys=[result_file_id])

    def __repr__(self):
        return f'<BackgroundTask {self.id} ({self.task_type} - {self.status})>'