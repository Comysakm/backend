
from app.extensions import db
from datetime import datetime, timezone
import nanoid


class ModelVersion(db.Model):
    __tablename__ = 'model_versions'

    id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.String(50), db.ForeignKey('geological_models.model_id'), nullable=False)
    version_id = db.Column(db.String(50), unique=True, nullable=False, default=lambda: nanoid.generate(), index=True)
    version_number = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text)
    grid_size_x = db.Column(db.Integer)
    grid_size_y = db.Column(db.Integer)
    grid_size_z = db.Column(db.Integer)
    spacing_x = db.Column(db.Numeric(10, 2))
    spacing_y = db.Column(db.Numeric(10, 2))
    spacing_z = db.Column(db.Numeric(10, 2))
    spacing_unit = db.Column(db.String(20), nullable=False, default='m')
    create_by = db.Column(db.Integer, nullable=False)
    create_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    update_by = db.Column(db.Integer)
    update_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                            onupdate=lambda: datetime.now(timezone.utc))

    # --- 关系定义 ---
    model = db.relationship('GeologicalModel', foreign_keys=[model_id], back_populates='versions')
    files = db.relationship('ModelFile', foreign_keys='ModelFile.version_id', back_populates='version',
                            cascade='all, delete-orphan', lazy='select')
    def __repr__(self):
        return f'<ModelVersion id={self.id} version={self.version_number}>'