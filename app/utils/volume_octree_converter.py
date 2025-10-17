import os
import numpy as np
from flask import current_app
from .convert_to_vti import load_vox_data


class OctreeNode:
    """体八叉树节点类，每个叶子节点代表一个体素块的平均值"""
    def __init__(self, min_coord, size, data):
        minx, miny, minz = min_coord
        sx, sy, sz = size
        sub_data = data[minz:minz + sz, miny:miny + sy, minx:minx + sx]

        if sx <= 1 and sy <= 1 and sz <= 1:
            self.is_leaf = True
            self.value = sub_data.flatten()[0] if sub_data.size > 0 else 0.0
            self.children = None
            return

        vals = sub_data.flatten()
        if vals.size == 0:
            self.is_leaf = True
            self.value = 0.0
            self.children = None
            return

        fluctuation = np.max(vals) - np.min(vals)

        if fluctuation <= 50:
            self.is_leaf = True
            self.value = np.mean(vals)
            self.children = None
        else:
            if min(sx, sy, sz) < 2:
                self.is_leaf = True
                self.value = np.mean(vals)
                self.children = None
                return

            self.is_leaf = False
            self.children = []

            halfx = (sx + 1) // 2
            halfy = (sy + 1) // 2
            halfz = (sz + 1) // 2

            for dx in [0, 1]:
                for dy in [0, 1]:
                    for dz in [0, 1]:
                        cx = minx + dx * halfx
                        cy = miny + dy * halfy
                        cz = minz + dz * halfz
                        csx = halfx if dx == 0 else sx - halfx
                        csy = halfy if dy == 0 else sy - halfy
                        csz = halfz if dz == 0 else sz - halfz
                        self.children.append(OctreeNode((cx, cy, cz), (csx, csy, csz), data))

    def save(self, f):
        if self.is_leaf:
            f.write(b'\x00')
            f.write(np.array([self.value], dtype='<f4').tobytes())
        else:
            f.write(b'\x01')
            for child in self.children:
                child.save(f)


def convert_vox_to_voctree(vox_path, voctree_path, grid_size_x, grid_size_y, grid_size_z):
    """将 vox 文件转换为体八叉树文件，返回文件大小"""
    try:
        data = load_vox_data(vox_path, grid_size_x, grid_size_y, grid_size_z)
        root = OctreeNode((0, 0, 0), (grid_size_x, grid_size_y, grid_size_z), data)

        with open(voctree_path, 'wb') as f:
            f.write(np.array([grid_size_x, grid_size_y, grid_size_z], dtype='<u4').tobytes())
            root.save(f)

        file_size = os.path.getsize(voctree_path)
        current_app.logger.info(f"Converted vox to voctree: {voctree_path}, size={file_size/1024:.1f}KB")
        return file_size
    except Exception as e:
        current_app.logger.error(f"Failed to convert vox to voctree: {str(e)}")
        raise