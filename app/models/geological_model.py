# app/models/geological_model.py

# app/models/geological_model.py
from app.extensions import db
from datetime import datetime, timezone
import nanoid


class GeologicalModel(db.Model):
    __tablename__ = 'geological_models'

    id = db.Column(db.Integer, primary_key=True)

    # 由 nanoid 生成
    model_id = db.Column(db.String(50), unique=True, nullable=False, default=lambda: nanoid.generate(), index=True)

    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(255))

    # 【注意】这个字段是 INT，它将关联到 model_versions 表的 INT 主键 id
    current_version_id = db.Column(db.String(50), nullable=False)
    current_version_number = db.Column(db.Integer)
    create_by = db.Column(db.Integer, nullable=False)
    create_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    update_by = db.Column(db.Integer)
    update_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                            onupdate=lambda: datetime.now(timezone.utc))

    versions = db.relationship(
        'ModelVersion',
        foreign_keys='ModelVersion.model_id',  # 明确指定外键
        back_populates='model',
        cascade='all, delete-orphan',
        lazy='select'
    )

    files = db.relationship(
        'ModelFile',
        foreign_keys='ModelFile.model_id',  # 明确指定外键
        back_populates='model',
        cascade='all, delete-orphan',
        lazy='dynamic'
    )
    def __repr__(self):
        return f'<GeologicalModel {self.name}>'