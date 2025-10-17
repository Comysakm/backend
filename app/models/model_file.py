
from app.extensions import db
from datetime import datetime, timezone
import nanoid


class ModelFile(db.Model):
    __tablename__ = 'model_files'

    id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.String(50), db.ForeignKey('geological_models.model_id'), nullable=False)
    version_id = db.Column(db.String(50), db.ForeignKey('model_versions.version_id'), nullable=False)
    file_id = db.Column(db.String(50), unique=True, nullable=False, default=lambda: nanoid.generate(), index=True)
    file_format = db.Column(db.String(50), nullable=False)
    file_path = db.Column(db.String(500), nullable=False, unique=True)
    file_size_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    create_by = db.Column(db.Integer, nullable=False)
    create_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    update_by = db.Column(db.Integer)
    update_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                            onupdate=lambda: datetime.now(timezone.utc))

    # --- 关系定义 ---
    model = db.relationship('GeologicalModel', foreign_keys=[model_id], back_populates='files')
    version = db.relationship('ModelVersion', foreign_keys=[version_id], back_populates='files')


    # 一个源文件可能被用于创建多个后台任务
    source_for_tasks = db.relationship(
        'BackgroundTask',
        foreign_keys='BackgroundTask.source_file_id',
        back_populates='source_file',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    # 一个文件也可能是某个后台任务的产出结果
    result_of_task = db.relationship(
        'BackgroundTask',
        foreign_keys='BackgroundTask.result_file_id',
        back_populates='result_file',
        lazy='dynamic'
    )

    def __repr__(self):
        return f'<ModelFile {self.file_path}>'