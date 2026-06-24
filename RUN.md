# RUN.md — 5 分钟快速启动指南

## 前置要求

- **Docker** ≥ 24.0 + **Docker Compose V2** (`docker compose`)
- **Python** ≥ 3.11（本地运行 Agent 时需要）
- 8 GB 可用磁盘空间

## 第一步：克隆 & 安装 (30 秒)

```bash
cd mining-daily-agent
pip install -r requirements.txt
```

## 第二步：一键启动所有服务 (60 秒)

```bash
# 构建并启动 3 个 MCP Server + Agent 环境
docker compose up -d --build

# 检查服务状态
docker compose ps
```

预期输出：
```
NAME                   STATUS    PORTS
mining-news-mcp       running   0.0.0.0:8001->8001/tcp
mineral-pdf-mcp       running   0.0.0.0:8002->8002/tcp
lme-price-mcp         running   0.0.0.0:8003->8003/tcp
```

## 第三步：验证 MCP 连通性 (30 秒)

```bash
# 运行 MCP 连通性测试
bash tools/scripts/test_mcp.sh
```

预期输出：
```
✓ mining-news-mcp (8001) — search_news OK
✓ mineral-pdf-mcp (8002) — extract_resources OK
✓ lme-price-mcp   (8003) — get_price OK
All 3 MCP servers healthy.
```

## 第四步：运行 Agent 日报生成 (30 秒)

```bash
cd src/agent

# 测试查询：Pilbara 锂矿简报
python main.py "给我生成一份关于 Pilbara 锂矿的今日简报"

# 自定义查询
python main.py "生成一份关于刚果钴矿的近 7 天简报"
```

输出示例：
```markdown
# 🏔️ Pilbara 锂矿日报 — 2026-06-24

## 📰 新闻摘要
- Pilbara Minerals 公布 Q2 锂精矿产量 18.2 万吨，环比增长 12%
- 澳大利亚政府批准 Pilgangoora 矿区扩建计划
- 中国锂盐价格企稳，下游补库需求回升
...

## 📊 储量数据 (NI 43-101)
| 类别 | 矿石量 (Mt) | 品位 (Li₂O%) | 
|------|------------|-------------|
| Indicated | 213.0 | 1.18% |
| Inferred | 96.4 | 1.05% |
...

## 📈 价格走势 (近 30 天)
- 锂辉石精矿 (SC6): $1,480/t, 月涨 +3.2%
- 碳酸锂 (电池级): ¥108,500/t, 月涨 +1.8%
...

## ⚠️ 风险提示
- 锂价中期承压：非洲新产能陆续释放
- 政策风险：澳大利亚 FIRB 审查趋严
...

## 🔗 引用源
- [Pilbara Minerals Q2 Report](https://...)
- [LME Lithium Price](https://...)
...
```

## 第五步：集成到 Claude Desktop / Cursor (30 秒)

将以下配置添加到 Claude Desktop 的 `mcp-config.json`：

```bash
# macOS
cp mcp-config.json ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

```powershell
# Windows PowerShell
copy mcp-config.json $env:APPDATA\Claude\claude_desktop_config.json
```

重启 Claude Desktop，即可在对话中直接调用 MCP Tool。

---

## 常见问题

### Q: 某个 MCP Server 启动失败？
```bash
docker compose logs mining-news-mcp   # 查看具体日志
docker compose restart mining-news-mcp # 重启
```

### Q: Python 模块找不到？
```bash
pip install -e .   # pip ≥ 21.3 自动读取 pyproject.toml
```

### Q: 端口被占用？
```powershell
# Windows PowerShell
netstat -ano | findstr :8001
# 找到 PID 后: taskkill /PID <PID> /F
# 或修改 docker-compose.yml 中的端口映射
```

## 停止所有服务

```bash
docker compose down
```
