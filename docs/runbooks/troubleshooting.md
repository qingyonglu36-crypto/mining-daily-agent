# 矿权日报 Agent — 故障处理手册

## 服务健康检查

```bash
# 检查所有容器状态
docker compose ps

# 检查单个服务日志
docker compose logs mining-news-mcp --tail=50
docker compose logs mineral-pdf-mcp --tail=50
docker compose logs lme-price-mcp --tail=50

# MCP 连通性测试
bash tools/scripts/test_mcp.sh
```

## 常见故障

### 1. MCP Server 启动失败

**症状**: `docker compose up` 后容器状态为 `Exited` 或不断重启

**排查**:
```bash
docker compose logs mining-news-mcp

# 常见原因:
# - 端口被占用 → 修改 docker-compose.yml 端口映射
# - Python 模块找不到 → 检查 requirements.txt 是否变化
# - 环境变量缺失 → 检查 docker-compose.yml 中的 environment
```

**解决**:
```bash
docker compose build --no-cache mining-news-mcp
docker compose up -d mining-news-mcp
```

### 2. MCP Tool 返回超时

**症状**: Agent 调用 MCP Tool 后 30 秒无响应

**排查**:
```bash
curl http://localhost:8001/health

# 在 Windows PowerShell 中:
# Invoke-WebRequest -Uri http://localhost:8001/health

docker compose logs --tail=100 mining-news-mcp
```

**解决**:
```bash
docker compose restart mining-news-mcp
```

### 3. PDF 解析失败

**症状**: `extract_resources` 返回 `needs_human_review: true`

**原因**:
- PDF 格式与 NI 43-101 标准模板不匹配
- PDF 是扫描件（需要 OCR）
- 表格结构异常

**解决**:
1. 检查 PDF 是否为文本型（而非扫描件）
2. 如果是扫描件，需启用 OCR 方案（Tesseract）
3. 手动标注该 PDF 的表格位置

### 4. 新闻搜索无结果

**症状**: `search_news` 返回空列表

**排查**:
```bash
docker compose exec mining-news-mcp env | grep DATA_SOURCE

# Mock 模式 → 检查 mock 数据是否过期
# Real 模式 → 检查网络连通性和 API 状态
```

### 5. Agent 输出不完整

**症状**: 日报缺少某个板块（如无储量数据）

**原因**: 对应的 MCP Server 不可用或返回 error

**操作**: Agent 已内置降级逻辑，缺失板块标注"数据不可用"。需修复对应 MCP Server。

### 6. 端口被占用

**症状**: 容器启动时报 port already in use

**排查 (Windows)**:
```powershell
netstat -ano | findstr :8001
# 记下 PID 后到任务管理器结束进程，或修改 docker-compose.yml 端口
```

## 性能调优

### 并行调用优化
- Agent 默认并行调用 3 个 MCP Server
- 每个 Server 超时 30s，在 `mcp_client.py` 中配置
- 如果一个 Server 响应慢，不会阻塞其他 Server

### 内存优化
- PDF 解析后及时释放文件引用
- MCP Server 无状态设计，不长时间缓存数据

## 数据备份

```powershell
# Windows PowerShell — 备份 Mock 数据
Compress-Archive -Path src\*\mock_data\ -DestinationPath mock_data_backup.zip

# Git Bash — 备份 ADR 和架构文档
git add docs/ && git commit -m "docs: backup ADR and architecture"
```
