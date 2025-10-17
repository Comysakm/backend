from flask import request, Response, current_app, jsonify
from sqlalchemy.orm import joinedload
from app.extensions import db
from app.models import GeologicalModel, ModelVersion, ModelFile
from app.utils.convert_to_vti import load_vox_data
from vtk import vtkPolyData, vtkPoints, vtkXMLPolyDataWriter, vtkCellArray
from vtkmodules.util import numpy_support
import numpy as np
from io import BytesIO
import gzip
import time
import logging
import os
from . import bp

# 日志配置
logging.basicConfig(
    filename="log/pointcloud_with_verts.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

def create_vtp_bytes_with_verts(x_vals, y_vals, z_vals, scalar_vals):
    """
    生成 VTP（二进制）字节串，包含：
      - Points：点坐标 (x, y, z)
      - PointData：标量 ScalarValue
      - Verts：单点单元（每个单元由一个点构成）
    """
    points = vtkPoints()
    points.SetData(numpy_support.numpy_to_vtk(np.c_[x_vals, y_vals, z_vals], deep=True))

    scalars = numpy_support.numpy_to_vtk(scalar_vals, deep=True)
    scalars.SetName("ScalarValue")

    n_points = len(x_vals)
    verts_array = np.empty(n_points * 2, dtype=np.int64)
    verts_array[0::2] = 1
    verts_array[1::2] = np.arange(n_points, dtype=np.int64)

    vtk_verts_array = numpy_support.numpy_to_vtkIdTypeArray(verts_array, deep=True)
    verts = vtkCellArray()
    verts.SetCells(n_points, vtk_verts_array)

    polydata = vtkPolyData()
    polydata.SetPoints(points)
    polydata.GetPointData().SetScalars(scalars)
    polydata.SetVerts(verts)

    writer = vtkXMLPolyDataWriter()
    writer.SetInputData(polydata)
    writer.SetDataModeToBinary()
    writer.WriteToOutputStringOn()
    writer.Write()

    vtp_str = writer.GetOutputString()
    return vtp_str.encode('utf-8', errors='ignore') if isinstance(vtp_str, str) else bytes(vtp_str)

def gzip_bytes(data_bytes):
    """对二进制数据进行 gzip 压缩并返回 bytes。"""
    buffer = BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb') as gz:
        gz.write(data_bytes)
    buffer.seek(0)
    return buffer.getvalue()

@bp.route('/generate-vtp/<string:model_id>/<int:version_number>/<string:file_format>', methods=['POST'])
def generate_vtp(model_id, version_number, file_format):
    """
    根据 model_id、version_number、file_format 和数值范围生成 vtp 文件（gzip 压缩），直接返回。
    参数：
        model_id: 地质模型 ID
        version_number: 版本号
        file_format: 文件格式（必须为 'vox'）
        JSON body: {min_val: float, max_val: float}
    返回：
        gzip 压缩的 vtp 文件，或错误消息
    """
    req_start = time.time()

    # 参数验证
    t0 = time.time()
    if file_format.lower() != 'vox':
        return jsonify(success=False, message="Only vox format is supported for VTP generation"), 400

    data = request.get_json()
    min_val = data.get("min_val")
    max_val = data.get("max_val")
    if not isinstance(min_val, (int, float)) or not isinstance(max_val, (int, float)):
        return jsonify(success=False, message="min_val and max_val must be numbers"), 400
    if min_val >= max_val:
        return jsonify(success=False, message="min_val must be less than max_val"), 400
    param_time = time.time() - t0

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
        version = db.session.execute(version_stmt).scalar_one_or_none()
        if not version:
            return jsonify(success=False, message="Version not found"), 404

        # 查询 vox 文件
        vox_file = None
        for file in version.files:
            if file.file_format.lower() == 'vox':
                vox_file = file
                break
        if not vox_file:
            return jsonify(success=False, message="Vox file not found or unauthorized"), 404

        # 加载 vox 数据
        t1 = time.time()
        vox_path = os.path.join(current_app.config['UPLOAD_FOLDER'], vox_file.file_path)
        data = load_vox_data(vox_path, version.grid_size_x, version.grid_size_y, version.grid_size_z)
        load_time = time.time() - t1

        # 生成坐标网格
        t2 = time.time()
        x = np.linspace(0.0, version.spacing_x * (version.grid_size_x - 1), version.grid_size_x)
        y = np.linspace(0.0, version.spacing_y * (version.grid_size_y - 1), version.grid_size_y)
        z = np.linspace(0.0, version.spacing_z * (version.grid_size_z - 1), version.grid_size_z)
        X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
        X_FLAT, Y_FLAT, Z_FLAT = X.flatten(), Y.flatten(), Z.flatten()
        VALUES_FLAT = data.flatten()
        grid_time = time.time() - t2

        # 数据筛选
        t3 = time.time()
        mask = (VALUES_FLAT >= min_val) & (VALUES_FLAT <= max_val)
        x_vals, y_vals, z_vals, scalar_vals = X_FLAT[mask], Y_FLAT[mask], Z_FLAT[mask], VALUES_FLAT[mask]
        if len(x_vals) == 0:
            return jsonify(success=False, message="No data within the specified range"), 400
        filter_time = time.time() - t3

        # 生成 VTP
        t4 = time.time()
        vtp_bytes = create_vtp_bytes_with_verts(x_vals, y_vals, z_vals, scalar_vals)
        vtp_time = time.time() - t4

        # gzip 压缩
        t5 = time.time()
        gz_data = gzip_bytes(vtp_bytes)
        compress_time = time.time() - t5

        # 统计
        original_size = len(vtp_bytes)
        compressed_size = len(gz_data)
        compression_ratio = 100 * (1 - compressed_size / original_size) if original_size > 0 else 0
        total_time = time.time() - req_start

        logging.info(
            f"Generate VTP: model_id={model_id}, version={version_number}, range=({min_val},{max_val}), "
            f"points={len(x_vals)}, param_validation={param_time:.3f}s, load_data={load_time:.3f}s, "
            f"grid_gen={grid_time:.3f}s, filter={filter_time:.3f}s, vtp_gen={vtp_time:.3f}s, "
            f"compress={compress_time:.3f}s, original_size={original_size/1024/1024:.2f}MB, "
            f"compressed_size={compressed_size/1024/1024:.2f}MB, compression_ratio={compression_ratio:.1f}%, "
            f"total_time={total_time:.3f}s"
        )

        return Response(
            gz_data,
            mimetype="application/gzip",
            headers={
                "Content-Disposition": f"attachment; filename={os.path.splitext(os.path.basename(vox_file.file_path))[0]}.vtp.gz"
            }
        )

    except ValueError as e:
        logging.error(f"Invalid vox file: {str(e)}")
        return jsonify(success=False, message=f"Invalid vox file: {str(e)}"), 400
    except Exception as e:
        logging.error(f"Error in generate_vtp: {str(e)}", exc_info=True)
        return jsonify(success=False, message="An internal server error occurred"), 500