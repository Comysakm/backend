import os
import numpy as np
from vtk import vtkImageData, vtkXMLImageDataWriter
from vtkmodules.util import numpy_support
from flask import current_app


def load_vox_data(vox_path, grid_size_x, grid_size_y, grid_size_z):
    """加载 vox 文件并返回 numpy 数组"""
    try:
        raw_data = np.fromfile(vox_path, dtype=">f4")
        expected_size = grid_size_x * grid_size_y * grid_size_z
        if len(raw_data) != expected_size:
            raise ValueError(f"Expected data size {expected_size}, got {len(raw_data)}")
        return raw_data.reshape((grid_size_z, grid_size_y, grid_size_x)).byteswap().view(np.float32)
    except Exception as e:
        current_app.logger.error(f"Failed to load vox file {vox_path}: {str(e)}")
        raise


def convert_vox_to_vti(vox_path, vti_path, grid_size_x, grid_size_y, grid_size_z, spacing_x, spacing_y, spacing_z):
    """将 vox 文件转换为 vti 文件，返回文件大小"""
    try:
        data = load_vox_data(vox_path, grid_size_x, grid_size_y, grid_size_z)

        image_data = vtkImageData()
        image_data.SetDimensions(grid_size_x, grid_size_y, grid_size_z)
        image_data.SetSpacing(spacing_x, spacing_y, spacing_z)
        image_data.SetOrigin(0.0, 0.0, 0.0)

        vtk_data = numpy_support.numpy_to_vtk(data.ravel(), deep=True)
        vtk_data.SetName("ScalarValue")
        image_data.GetPointData().SetScalars(vtk_data)

        writer = vtkXMLImageDataWriter()
        writer.SetFileName(vti_path)
        writer.SetInputData(image_data)
        writer.SetDataModeToBinary()
        writer.Write()

        file_size = os.path.getsize(vti_path)
        current_app.logger.info(f"Converted vox to vti: {vti_path}, size={file_size/1024/1024:.2f}MB")
        return file_size
    except Exception as e:
        current_app.logger.error(f"Failed to convert vox to vti: {str(e)}")
        raise