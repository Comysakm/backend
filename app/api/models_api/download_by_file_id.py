# app/api/models_api/download_file.py
import os
from flask import current_app, send_from_directory, jsonify
from app.extensions import db
from app.models import ModelFile
from . import bp

@bp.route('/download/<string:file_id>', methods=['GET'])
def download_file(file_id):
    """
    直接通过文件的唯一业务ID下载文件。
    """
    try:
        # 1. 直接通过 file_id 查找文件记录
        stmt = db.select(ModelFile).where(ModelFile.file_id == file_id)
        file_record = db.session.execute(stmt).scalar_one_or_none()
        if not file_record:
            return jsonify(success=False, message="File not found"), 404

        # 2. 安全地发送文件
        # file_record.file_path 中存储的是相对路径，如 'model_id/version_id/filename.vox'
        return send_from_directory(
            current_app.config['UPLOAD_FOLDER'],
            file_record.file_path,
            as_attachment=True
        )

    except OSError as e:
        current_app.logger.error(f"File system error: {str(e)}")
        return jsonify(success=False, message="Failed to access file"), 500
    except Exception as e:
        current_app.logger.error(f"Unexpected error: {str(e)}")
        return jsonify(success=False, message="An internal server error occurred"), 500