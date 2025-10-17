import os
from flask import request, jsonify, current_app
from werkzeug.utils import secure_filename
import nanoid
from app.extensions import db
from app.models import GeologicalModel, ModelVersion, ModelFile
from app.utils import convert_vox_to_vti, convert_vox_to_poctree, convert_vox_to_voctree
from . import bp


@bp.route('/upload', methods=['POST'])
def upload_model():
    """
    上传 vox 文件，生成 vti、poctree 和 voctree 文件，记录到 ModelFile。
    """
    name = request.form.get('name')
    if not name:
        return jsonify(success=False, message="Model name is required."), 400

    if 'file' not in request.files:
        return jsonify(success=False, message="No file part."), 400

    file = request.files['file']
    if not file.filename:
        return jsonify(success=False, message="No file selected."), 400

    filename = secure_filename(file.filename)
    file_ext = os.path.splitext(filename)[1].lstrip('.').lower()
    if file_ext != 'vox':
        return jsonify(success=False, message="Only vox files supported."), 400

    try:
        grid_size_x = request.form.get('grid_size_x', type=int)
        grid_size_y = request.form.get('grid_size_y', type=int)
        grid_size_z = request.form.get('grid_size_z', type=int)
        spacing_x = request.form.get('spacing_x', type=float)
        spacing_y = request.form.get('spacing_y', type=float)
        spacing_z = request.form.get('spacing_z', type=float)
        if not all([grid_size_x, grid_size_y, grid_size_z, spacing_x, spacing_y, spacing_z]):
            return jsonify(success=False, message="Grid size and spacing required."), 400

        create_by = 1  # TODO: 从 JWT 或 session 获取

        # 创建模型和版本
        new_model = GeologicalModel(
            name=name,
            description=request.form.get('description'),
            location=request.form.get('location'),
            create_by=create_by
        )
        db.session.add(new_model)
        db.session.flush()

        first_version = ModelVersion(
            model_id=new_model.model_id,
            version_number=1,
            description="Initial version.",
            grid_size_x=grid_size_x,
            grid_size_y=grid_size_y,
            grid_size_z=grid_size_z,
            spacing_x=spacing_x,
            spacing_y=spacing_y,
            spacing_z=spacing_z,
            spacing_unit=request.form.get('spacing_unit', 'm'),
            create_by=create_by
        )
        db.session.add(first_version)
        db.session.flush()

        # 保存 vox 文件
        relative_dir = os.path.join(new_model.model_id, first_version.version_id)
        absolute_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], relative_dir)
        os.makedirs(absolute_dir, exist_ok=True)
        vox_path = os.path.join(absolute_dir, filename)
        if os.path.exists(vox_path):
            return jsonify(success=False, message="File already exists."), 400
        file.save(vox_path)

        # 创建 vox ModelFile
        vox_file_id = nanoid.generate()
        model_file_vox = ModelFile(
            file_id=vox_file_id,
            model_id=new_model.model_id,
            version_id=first_version.version_id,
            file_path=os.path.join(relative_dir, filename),
            file_format='vox',
            file_size_bytes=os.path.getsize(vox_path),
            create_by=create_by
        )
        db.session.add(model_file_vox)

        # 生成 vti 文件
        vti_filename = os.path.splitext(filename)[0] + '.vti'
        vti_path = os.path.join(absolute_dir, vti_filename)
        vti_size = convert_vox_to_vti(
            vox_path, vti_path, grid_size_x, grid_size_y, grid_size_z,
            spacing_x, spacing_y, spacing_z
        )
        vti_file_id = nanoid.generate()
        model_file_vti = ModelFile(
            file_id=vti_file_id,
            model_id=new_model.model_id,
            version_id=first_version.version_id,
            file_path=os.path.join(relative_dir, vti_filename),
            file_format='vti',
            file_size_bytes=vti_size,
            create_by=create_by
        )
        db.session.add(model_file_vti)

        # 生成点八叉树文件
        poctree_filename = os.path.splitext(filename)[0] + '.poctree'
        poctree_path = os.path.join(absolute_dir, poctree_filename)
        poctree_size = convert_vox_to_poctree(vox_path, poctree_path, grid_size_x, grid_size_y, grid_size_z)
        poctree_file_id = nanoid.generate()
        model_file_poctree = ModelFile(
            file_id=poctree_file_id,
            model_id=new_model.model_id,
            version_id=first_version.version_id,
            file_path=os.path.join(relative_dir, poctree_filename),
            file_format='poctree',
            file_size_bytes=poctree_size,
            create_by=create_by
        )
        db.session.add(model_file_poctree)

        # 生成体八叉树文件
        voctree_filename = os.path.splitext(filename)[0] + '.voctree'
        voctree_path = os.path.join(absolute_dir, voctree_filename)
        voctree_size = convert_vox_to_voctree(vox_path, voctree_path, grid_size_x, grid_size_y, grid_size_z)
        voctree_file_id = nanoid.generate()
        model_file_voctree = ModelFile(
            file_id=voctree_file_id,
            model_id=new_model.model_id,
            version_id=first_version.version_id,
            file_path=os.path.join(relative_dir, voctree_filename),
            file_format='voctree',
            file_size_bytes=voctree_size,
            create_by=create_by
        )
        db.session.add(model_file_voctree)

        # 更新模型当前版本
        new_model.current_version_id = first_version.version_id
        new_model.current_version_number = first_version.version_number
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Model uploaded successfully with vox, vti, poctree, and voctree files.',
            'model_id': new_model.model_id
        }), 201

    except ValueError as e:
        db.session.rollback()
        current_app.logger.error(f"Invalid vox file: {str(e)}")
        return jsonify(success=False, message=f"Invalid vox file: {str(e)}"), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error in upload_model: {str(e)}")
        return jsonify(success=False, message="An error occurred during file conversion"), 500