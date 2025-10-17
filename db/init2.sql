-- =================================================================
--  数据库创建
-- =================================================================

DROP DATABASE IF EXISTS `geological_data_db`;
CREATE DATABASE `geological_data_db` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE `geological_data_db`;

-- =================================================================
--  核心业务表
-- =================================================================

-- -----------------------------------------------------------------
--  表: geological_models - 地质模型元数据主表
-- -----------------------------------------------------------------
CREATE TABLE `geological_models` (
    `id` INT AUTO_INCREMENT PRIMARY KEY AUTO_INCREMENT,
    `model_id` VARCHAR(50) NOT NULL UNIQUE COMMENT 'model_id',
    `name` VARCHAR(255) NOT NULL COMMENT '模型名称，例如“区块X油藏模型”',
    `description` TEXT NULL COMMENT '模型的详细描述',
    `location` VARCHAR(255) NULL COMMENT '模型所在地区或工区',
    `current_version_id` VARCHAR(50) NULL COMMENT '指向当前活跃版本的ID',
    `current_version_number` INT NULL COMMENT '当前活跃版本的号',
    `create_by` INT NOT NULL COMMENT '创建此模型的用户ID',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
    `update_by` INT NULL COMMENT '最后修改此记录的用户ID',
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后修改时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='地质模型元数据主表';

-- -----------------------------------------------------------------
--  表: model_versions - 地质模型版本历史表
-- -----------------------------------------------------------------
CREATE TABLE `model_versions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `model_id` VARCHAR(50) NOT NULL COMMENT '所属的地质模型ID',
    `version_id` VARCHAR(50) NOT NULL UNIQUE COMMENT '版本ID',
    `version_number` INT NOT NULL COMMENT '递增的版本号 (例如 1, 2, 3)',
    `description` TEXT NULL COMMENT '对此版本变更的描述，例如“更新了A井的钻井轨迹”',
    `grid_size_x` INT UNSIGNED NULL COMMENT '模型X轴方向的点数',
    `grid_size_y` INT UNSIGNED NULL COMMENT '模型Y轴方向的点数',
    `grid_size_z` INT UNSIGNED NULL COMMENT '模型Z轴方向的点数',
    `spacing_x` DECIMAL(10, 2) NULL COMMENT 'X轴方向的点间隔',
    `spacing_y` DECIMAL(10, 2) NULL COMMENT 'Y轴方向的点间隔',
    `spacing_z` DECIMAL(10, 2) NULL COMMENT 'Z轴方向的点间隔',
    `spacing_unit` VARCHAR(20) NULL DEFAULT 'm' COMMENT '点间隔的单位 (例如 m, ft)',
    `create_by` INT NOT NULL COMMENT '创建此版本的用户ID',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
    `update_by` INT NULL COMMENT '最后修改此记录的用户ID',
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后修改时间',
    FOREIGN KEY (`model_id`) REFERENCES `geological_models`(`model_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='地质模型版本历史表';

-- -----------------------------------------------------------------
--  表: model_files - 模型文件索引表
-- -----------------------------------------------------------------
CREATE TABLE `model_files` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `model_id` VARCHAR(50) NOT NULL COMMENT '所属的地质模型ID (冗余字段，用于优化查询)',
    `version_id` VARCHAR(50) NOT NULL COMMENT '所属的模型版本ID',
    `file_id` VARCHAR(50) NOT NULL UNIQUE COMMENT '模型文件ID',
    `file_format` VARCHAR(50) NOT NULL COMMENT '文件格式 (例如 vox, point, octree)',
    `file_path` VARCHAR(500) NOT NULL UNIQUE COMMENT '文件在存储根目录下的相对路径，例如 “model_files/data.vox”',
    `file_size_bytes` BIGINT NULL COMMENT '文件大小（字节）',
    `create_by` INT NOT NULL COMMENT '创建此文件记录的用户ID',
    `create_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
    `update_by` INT NULL COMMENT '最后修改此记录的用户ID',
    `update_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后修改时间',
    FOREIGN KEY (`model_id`) REFERENCES `geological_models`(`model_id`) ON DELETE CASCADE,
    FOREIGN KEY (`version_id`) REFERENCES `model_versions`(`version_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='模型文件索引表';

-- =================================================================
--  后台任务管理
-- =================================================================

-- -----------------------------------------------------------------
--  表: background_tasks - 后台任务跟踪表
-- -----------------------------------------------------------------
CREATE TABLE `background_tasks` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `task_id` VARCHAR(50) NOT NULL UNIQUE COMMENT '任务的唯一标识符',
    `task_type` VARCHAR(100) NOT NULL COMMENT '任务类型 (例如 CONVERT_TO_POINTCLOUD)',
    `status` VARCHAR(20) NOT NULL DEFAULT 'PENDING' COMMENT '任务状态 (PENDING, RUNNING, COMPLETED, FAILED)',
    `source_file_id` VARCHAR(50) NOT NULL COMMENT '用于转换的源文件ID',
    `result_file_id` VARCHAR(50) NULL COMMENT '任务成功后生成的结果文件ID',
    `error_message` TEXT NULL COMMENT '如果任务失败，记录错误信息',
    `created_time` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '任务创建时间',
    `completed_time` DATETIME NULL COMMENT '任务完成时间',
    FOREIGN KEY (`source_file_id`) REFERENCES `model_files`(`file_id`) ON DELETE CASCADE,
    FOREIGN KEY (`result_file_id`) REFERENCES `model_files`(`file_id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='后台任务跟踪表';