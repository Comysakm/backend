import os
import numpy as np
from flask import current_app
from .convert_to_vti import load_vox_data


class PointOctreeNode:
    """点八叉树节点类，每个叶子节点代表一个采样点"""
    def __init__(self, min_coord, size, data, max_depth=10, current_depth=0):
        minx, miny, minz = min_coord
        sx, sy, sz = size

        if current_depth >= max_depth or min(sx, sy, sz) <= 1:
            self.is_leaf = True
            center_x = minx + sx // 2
            center_y = miny + sy // 2
            center_z = minz + sz // 2
            if 0 <= center_x < data.shape[2] and 0 <= center_y < data.shape[1] and 0 <= center_z < data.shape[0]:
                self.value = data[center_z, center_y, center_x]
            else:
                self.value = 0.0
            self.position = (center_x, center_y, center_z)
            self.children = None
            return

        sub_data = data[minz:minz + sz, miny:miny + sy, minx:minx + sx]
        vals = sub_data.flatten()

        if vals.size == 0:
            self.is_leaf = True
            self.value = 0.0
            self.position = (minx + sx // 2, miny + sy // 2, minz + sz // 2)
            self.children = None
            return

        fluctuation = np.max(vals) - np.min(vals)

        if fluctuation <= 50:
            self.is_leaf = True
            center_x = minx + sx // 2
            center_y = miny + sy // 2
            center_z = minz + sz // 2
            if 0 <= center_x < data.shape[2] and 0 <= center_y < data.shape[1] and 0 <= center_z < data.shape[0]:
                self.value = data[center_z, center_y, center_x]
            else:
                self.value = np.mean(vals) if vals.size > 0 else 0.0
            self.position = (center_x, center_y, center_z)
            self.children = None
        else:
            if min(sx, sy, sz) < 2:
                self.is_leaf = True
                center_x = minx + sx // 2
                center_y = miny + sy // 2
                center_z = minz + sz // 2
                if 0 <= center_x < data.shape[2] and 0 <= center_y < data.shape[1] and 0 <= center_z < data.shape[0]:
                    self.value = data[center_z, center_y, center_x]
                else:
                    self.value = np.mean(vals) if vals.size > 0 else 0.0
                self.position = (center_x, center_y, center_z)
                self.children = None
                return

            self.is_leaf = False
            self.children = []

            halfx = (sx + 1) // 2
            halfy = (sy + 1) // 2
            halfz = (sz + 1) // 2

            for dz in [0, 1]:
                for dy in [0, 1]:
                    for dx in [0, 1]:
                        cx = minx + dx * halfx
                        cy = miny + dy * halfy
                        cz = minz + dz * halfz
                        csx = halfx if dx == 0 else sx - halfx
                        csy = halfy if dy == 0 else sy - halfy
                        csz = halfz if dz == 0 else sz - halfz
                        self.children.append(PointOctreeNode(
                            (cx, cy, cz), (csx, csy, csz), data, max_depth, current_depth + 1
                        ))

    def save(self, f):
        if self.is_leaf:
            f.write(b'\x00')
            f.write(np.array([self.value], dtype='<f4').tobytes())
            f.write(np.array(self.position, dtype='<f4').tobytes())
        else:
            f.write(b'\x01')
            for child in self.children:
                child.save(f)


def convert_vox_to_poctree(vox_path, poctree_path, grid_size_x, grid_size_y, grid_size_z):
    """将 vox 文件转换为点八叉树文件，返回文件大小"""
    try:
        data = load_vox_data(vox_path, grid_size_x, grid_size_y, grid_size_z)
        max_depth = int(np.log2(min(grid_size_x, grid_size_y, grid_size_z))) + 1
        root = PointOctreeNode((0, 0, 0), (grid_size_x, grid_size_y, grid_size_z), data, max_depth)

        with open(poctree_path, 'wb') as f:
            f.write(np.array([grid_size_x, grid_size_y, grid_size_z], dtype='<u4').tobytes())
            root.save(f)

        file_size = os.path.getsize(poctree_path)
        current_app.logger.info(f"Converted vox to poctree: {poctree_path}, size={file_size/1024:.1f}KB")
        return file_size
    except Exception as e:
        current_app.logger.error(f"Failed to convert vox to poctree: {str(e)}")
        raise