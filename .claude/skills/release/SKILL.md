# Skill: 版本发布 (Release)

## 触发条件
- 用户请求 "发版" / "release" / "发布一个新版本"
- 完成一个 Milestone 后

## 标准化流程

### 1. 版本号规范
遵循 SemVer：`MAJOR.MINOR.PATCH`

| 变更类型 | 版本升级 | 示例 |
|---------|---------|------|
| Bug 修复 | PATCH +1 | 0.1.0 → 0.1.1 |
| 新增向后兼容功能 | MINOR +1 | 0.1.1 → 0.2.0 |
| 不兼容的 API 变更 | MAJOR +1 | 0.2.0 → 1.0.0 |

### 2. 发布前检查清单

- [ ] 所有测试通过: `pytest tests/`
- [ ] 类型检查通过: `mypy src/`
- [ ] Lint 通过: `ruff check src/`
- [ ] MCP 连通性验证: `bash tools/scripts/test_mcp.sh`
- [ ] Agent 端到端测试通过: `cd src/agent && python main.py "Pilbara 锂矿今日简报"`
- [ ] README.md 和 RUN.md 与当前版本一致
- [ ] `requirements.txt` 依赖版本已锁定

### 3. 发布操作

```bash
# 1. 更新版本号
# 2. 生成变更日志
git log $(git describe --tags --abbrev=0 2>/dev/null || echo HEAD)..HEAD --oneline > CHANGELOG.md
# 3. 创建标签
git tag -a v{X.Y.Z} -m "Release v{X.Y.Z}"
# 4. 推送
git push origin main --tags
```

### 4. 发布后同步
- [ ] 更新 docs/architecture.md 如架构有变化
- [ ] 如有新增 ADR，确保记录在 docs/decisions/
- [ ] 如有新 Skill，确保 .claude/skills/ 已更新

### 5. Docker 镜像发布
```bash
docker-compose build
docker-compose push
```

### 6. 回滚方案
```bash
git checkout $(git describe --tags --abbrev=0 --match="v*" --exclude="v{X.Y.Z}")
docker-compose down && docker-compose up -d
```
