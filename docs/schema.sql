-- DeepSeek 聊天页面 数据库结构（MySQL 8 / utf8mb4）

CREATE TABLE IF NOT EXISTS users (
  id            BIGINT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(50)  NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  created_at     DATETIME     NOT NULL,
  UNIQUE KEY uk_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS conversations (
  id         BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id    BIGINT      NOT NULL,
  title      VARCHAR(255) NOT NULL DEFAULT '新对话',
  created_at DATETIME    NOT NULL,
  updated_at DATETIME    NOT NULL,
  KEY idx_conv_user (user_id),
  CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS messages (
  id               BIGINT AUTO_INCREMENT PRIMARY KEY,
  conversation_id  BIGINT      NOT NULL,
  role             VARCHAR(20) NOT NULL,
  content          TEXT        NOT NULL,
  thinking         TEXT        NULL,
  model            VARCHAR(100) NOT NULL,
  enable_search    BOOLEAN     NOT NULL DEFAULT FALSE,
  enable_thinking  BOOLEAN     NOT NULL DEFAULT FALSE,
  created_at       DATETIME    NOT NULL,
  KEY idx_msg_conv (conversation_id),
  CONSTRAINT fk_msg_conv FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
  CONSTRAINT ck_messages_role CHECK (role IN ('user', 'assistant'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
