from flask import jsonify, request, url_for
from app.extensions import db
from app.models import GeologicalModel, ModelVersion, ModelFile
from . import bp
import logging

logging.basicConfig(
    filename="log/api.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

@bp.route('get_model_list', methods=['GET'])
def get_model_list():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        name_filter = request.args.get('name', type=str)
        location_filter = request.args.get('location', type=str)

        if per_page > 100 or per_page < 1:
            return jsonify(success=False, message="per_page must be between 1 and 100"), 400
        if page < 1:
            return jsonify(success=False, message="page must be positive"), 400

        # 构建查询
        query = db.session.query(GeologicalModel).filter_by()
        if name_filter:
            query = query.filter(GeologicalModel.name.ilike(f'%{name_filter}%'))
        if location_filter:
            query = query.filter(GeologicalModel.location.ilike(f'%{location_filter}%'))

        # 分页
        total = query.count()
        models = query.order_by(GeologicalModel.create_time.desc()).offset((page - 1) * per_page).limit(per_page).all()

        # 构建响应
        models_data = []
        for model in models:
            current_version = db.session.query(ModelVersion).filter_by(
                version_id=model.current_version_id
            ).first()

            if not current_version:
                logging.info(f"Current version not found for model {model.model_id}")
                continue

            files = db.session.query(ModelFile).filter_by(version_id=current_version.version_id).all()
            files_dict = {
                file.file_format: {
                    'file_id': file.file_id,
                    'download_url': url_for(
                        'models_api.download_model_file',
                        model_id=model.model_id,
                        version_number=current_version.version_number,
                        file_format=file.file_format,
                        _external=True
                    )
                } for file in files
            }

            models_data.append({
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
                        model_id=model.model_id,
                        version_number=current_version.version_number,
                        file_format='vox',
                        _external=True
                    )
                }
            })

        response = {
            'success': True,
            'data': {
                'total': total,
                'page': page,
                'per_page': per_page,
                'models': models_data
            }
        }
        logging.info(f"Successfully retrieved models list, page {page}")
        return jsonify(response)

    except Exception as e:
        logging.error(f"Error in get_models_list: {str(e)}", exc_info=True)
        return jsonify(success=False, message="An internal server error occurred"), 500