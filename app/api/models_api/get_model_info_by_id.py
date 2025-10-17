# app/api/models_api/get_model_info_by_id.py
from flask import jsonify, url_for
from app.extensions import db
from app.models import GeologicalModel, ModelVersion, ModelFile
from sqlalchemy.orm import joinedload
from . import bp
import logging

logging.basicConfig(
    filename="log/api.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)


@bp.route('/get_model_info/<string:model_id>', methods=['GET'])
def get_model_by_id(model_id):
    try:
        # 查询模型，预加载 versions
        stmt = db.select(GeologicalModel).where(GeologicalModel.model_id == model_id).options(
            joinedload(GeologicalModel.versions))
        result = db.session.execute(stmt).unique().scalar_one_or_none()

        if not result:
            logging.info(f"Model not found: {model_id}")
            return jsonify(success=False, message="Model not found"), 404

        model = result
        current_version = next((v for v in model.versions if v.version_id == model.current_version_id), None)

        if not current_version:
            logging.info(f"Current version not found for model: {model_id}")
            return jsonify(success=False, message="Current version not found"), 404

        # 查询文件
        files = db.session.query(ModelFile).filter_by(version_id=current_version.version_id).all()
        files_dict = {
            file.file_format: {
                'file_id': file.file_id,
                'download_url': url_for(
                    'models_api.download_model_file',
                    model_id=model_id,
                    version_number=current_version.version_number,
                    file_format=file.file_format,
                    _external=True
                )
            } for file in files
        }

        # 构建响应
        response = {
            'success': True,
            'data': {
                'model_id': model.model_id,
                'name': model.name,
                'description': model.description,
                'location': model.location,
                'current_version_number': model.current_version_number,
                'create_time': model.create_time.isoformat(),
                'update_time': model.update_time.isoformat(),
                'current_version_info': {
                    'version_id': current_version.version_id,
                    'version_number': current_version.version_number,
                    'description': current_version.description,
                    'grid_size_x': current_version.grid_size_x,
                    'grid_size_y': current_version.grid_size_y,
                    'grid_size_z': current_version.grid_size_z,
                    'spacing_x': current_version.spacing_x,
                    'spacing_y': current_version.spacing_y,
                    'spacing_z': current_version.spacing_z,
                    'spacing_unit': current_version.spacing_unit,
                    'create_time': current_version.create_time.isoformat(),
                    'update_time': current_version.update_time.isoformat(),
                    'files': files_dict,
                    'generate_vtp_url': url_for(
                        'models_api.generate_vtp',
                        model_id=model_id,
                        version_number=current_version.version_number,
                        file_format='vox',
                        _external=True
                    )
                }
            }
        }
        logging.info(f"Successfully retrieved model info: {model_id}")
        return jsonify(response)

    except Exception as e:
        logging.error(f"Error in get_model_by_id: {str(e)}", exc_info=True)
        return jsonify(success=False, message="An internal server error occurred"), 500