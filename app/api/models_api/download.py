from flask import jsonify, send_file, current_app
from sqlalchemy.orm import joinedload
from app.extensions import db
from app.models import GeologicalModel, ModelVersion, ModelFile
from . import bp
import os


@bp.route('/download/<string:model_id>/<int:version_number>/<string:file_format>', methods=['GET'])
def download_model_file(model_id, version_number, file_format):
    """
    通过 model_id、version_number 和 file_format 下载模型文件。
    参数：
        model_id: 地质模型 ID
        version_number: 版本号
        file_format: 文件格式（vox, vti, poctree, voctree）
    返回：
        文件下载响应，或错误消息
    """
    try:
        # 查询模型
        stmt = db.select(GeologicalModel).where(GeologicalModel.model_id == model_id)
        model = db.session.execute(stmt).scalar_one_or_none()
        if not model:
            return jsonify(success=False, message="Model not found"), 404

        # 查询版本
        version_stmt = db.select(ModelVersion).where(
            ModelVersion.model_id == model_id,
            ModelVersion.version_number == version_number
        ).options(joinedload(ModelVersion.files))
        version = db.session.execute(version_stmt).unique().scalar_one_or_none()
        if not version:
            return jsonify(success=False, message="Version not found"), 404

        # 查询文件
        target_file = None
        for file in version.files:
            if file.file_format.lower() == file_format.lower():
                target_file = file
                break

        if not target_file:
            return jsonify(success=False, message="File not found or unauthorized"), 404

        # 构造文件路径
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], target_file.file_path)
        if not os.path.exists(file_path):
            current_app.logger.error(f"File not found on disk: {file_path}")
            return jsonify(success=False, message="File not found"), 404

        # 设置下载文件名
        filename = os.path.basename(target_file.file_path)
        return send_file(
            file_path,
            as_attachment=True,
            download_name=filename,
            mimetype='application/octet-stream'  # 通用二进制文件类型
        )

    except Exception as e:
        current_app.logger.error(f"Error in download_model_file: {str(e)}")
        return jsonify(success=False, message="An internal server error occurred"), 500