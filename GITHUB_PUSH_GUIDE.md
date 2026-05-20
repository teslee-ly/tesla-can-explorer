# 🚀 GitHub 发布指南 - NIO FSD 里程与换挡监控插件

## ✅ 已完成的工作

您已成功创建并提交了以下文件到本地 Git 仓库：

### 📁 插件文件结构
```
plugins/nio-fsd-mileage-gear/
├── plugin.json          (1.5 KB) - 核心插件定义文件
└── README.md            (4.8 KB) - 详细功能文档
```

### 📝 提交记录
- **Commit ID**: `f7f6ff1`
- **提交信息**: feat: add NIO FSD mileage and gear monitor plugin
- **包含内容**:
  - FSD 里程统计（总量 + 最近 5 次行程）
  - FSD 倒车监测
  - 自动换挡条件检测
  - CAN 帧日志循环队列（最多 1000 条）
  - 完整安装和使用文档

---

## 🔧 推送到 GitHub 的步骤

由于推送需要 GitHub 认证，请按以下步骤手动操作：

### 方式 1：使用 GitHub Token（推荐）

#### 步骤 1：创建 Personal Access Token
1. 访问 https://github.com/settings/tokens
2. 点击 **Generate new token** → **Generate new token (classic)**
3. 填写备注（如：ev-open-can-tools-push）
4. 勾选权限：**repo** (Full control of private repositories)
5. 点击 **Generate token**
6. **复制生成的 token**（只显示一次！）

#### 步骤 2：配置 Git 凭证
```bash
# 替换 YOUR_USERNAME 和 YOUR_TOKEN
git remote set-url origin https://YOUR_USERNAME:YOUR_TOKEN@github.com/teslee-ly/ev-open-can-tools.git

# 推送到 GitHub
git push -u origin qwen-code-e551812e-b9a9-4159-820d-32cb9527902f --force
```

### 方式 2：使用 SSH 密钥

#### 步骤 1：生成 SSH 密钥（如果没有）
```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

#### 步骤 2：添加公钥到 GitHub
1. 复制公钥内容：
   ```bash
   cat ~/.ssh/id_ed25519.pub
   ```
2. 访问 https://github.com/settings/keys
3. 点击 **New SSH key**
4. 粘贴公钥内容并保存

#### 步骤 3：切换为 SSH 协议并推送
```bash
# 切换远程 URL 为 SSH
git remote set-url origin git@github.com:teslee-ly/ev-open-can-tools.git

# 推送到 GitHub
git push -u origin qwen-code-e551812e-b9a9-4159-820d-32cb9527902f --force
```

### 方式 3：使用 GitHub Desktop（图形界面）

1. 下载并安装 [GitHub Desktop](https://desktop.github.com/)
2. 登录您的 GitHub 账号
3. 添加本地仓库：
   - File → Add Local Repository
   - 选择 `/workspace` 目录
4. 点击 **Push origin** 按钮

---

## 📊 插件安装 URL

推送成功后，用户可以通过以下 URL 安装插件：

```
https://raw.githubusercontent.com/teslee-ly/ev-open-can-tools/qwen-code-e551812e-b9a9-4159-820d-32cb9527902f/plugins/nio-fsd-mileage-gear/plugin.json
```

如果合并到 main 分支，URL 将变为：
```
https://raw.githubusercontent.com/teslee-ly/ev-open-can-tools/main/plugins/nio-fsd-mileage-gear/plugin.json
```

---

## 🔍 验证清单

在推送前，请确认：

- [ ] 插件文件已创建 (`plugins/nio-fsd-mileage-gear/plugin.json`)
- [ ] README 文档已创建 (`plugins/nio-fsd-mileage-gear/README.md`)
- [ ] 本地 Git 提交成功 (`git log` 可见)
- [ ] GitHub Token 或 SSH 密钥已配置
- [ ] 远程仓库 URL 正确设置

运行以下命令验证：
```bash
# 查看提交历史
git log --oneline -5

# 查看远程仓库
git remote -v

# 查看待推送的文件
git status
```

---

## ⚠️ 注意事项

1. **权限要求**: 您需要对 `teslee-ly/ev-open-can-tools` 仓库有写入权限
2. **分支策略**: 当前提交在独立分支，可选择：
   - 直接推送到该分支
   - 创建 Pull Request 合并到 main 分支
3. **Token 安全**: 不要将 Token 提交到代码库或使用后留在命令行历史中
4. **插件测试**: 建议在推送前使用本地测试验证插件功能

---

## 🎯 后续步骤

1. **推送到 GitHub**（按上述方式操作）
2. **创建 Pull Request**（如需合并到 main 分支）
3. **更新项目文档**（在主 README 中添加新插件链接）
4. **通知社区**（在 Issues 或 Discussions 中宣布新插件）

---

## 📞 需要帮助？

如果遇到推送问题，可以：
1. 检查网络连接
2. 验证 GitHub 账号权限
3. 重新生成 Token
4. 查看 Git 错误日志

祝发布顺利！🎉
