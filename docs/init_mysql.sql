CREATE TABLE IF NOT EXISTS `conversations` (
  `id` varchar(36) NOT NULL COMMENT 'UUID，会话唯一标识',
  `title` varchar(255) NOT NULL COMMENT '会话标题',
  `document_ids` json DEFAULT null COMMENT '关联的文档ID列表',
  `created_at` datetime NOT NULL COMMENT '创建时间',
  `updated_at` datetime NOT NULL COMMENT '更新时间',
  `metadata` json DEFAULT NULL COMMENT '扩展元数据',
  PRIMARY KEY (`id`),
  KEY `idx_created_at` (`created_at` DESC)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='会话表';

CREATE TABLE IF NOT EXISTS`messages` (
  `id` varchar(36) NOT NULL COMMENT 'UUID，消息唯一标识',
  `conversation_id` varchar(36) NOT NULL COMMENT '所属会话ID',
  `content` text NOT NULL COMMENT '消息内容',
  `role` varchar(20) NOT NULL COMMENT 'user / assistant',
  `references` json DEFAULT null COMMENT '引用来源信息',
  `tokens_used` int DEFAULT 0 COMMENT '消耗的Token数',
  `created_at` datetime NOT NULL COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_conv_created` (`conversation_id`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息表';


CREATE TABLE IF NOT EXISTS`documents` (
  `id` varchar(36) NOT NULL COMMENT 'UUID，文档唯一标识',
  `name` varchar(255) NOT NULL COMMENT '文档原始文件名',
  `description` text DEFAULT NULL COMMENT '文档描述',
  `file_path` varchar(512) NOT NULL COMMENT '存储路径',
  `file_type` varchar(50) NOT NULL COMMENT '文件扩展名',
  `file_size` int NOT NULL COMMENT '文件大小（字节）',
  `status` varchar(20) DEFAULT 'pending' COMMENT 'pending/processing/completed/failed',
  `chunk_count` int DEFAULT 0 COMMENT '分块数量',
  `metadata` json DEFAULT null COMMENT '扩展元数据',
  `created_at` datetime NOT NULL COMMENT '创建时间',
  `updated_at` datetime NOT NULL COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_status` (`status`),
  KEY `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文档表';