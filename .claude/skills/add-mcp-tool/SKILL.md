# Skill: 新增 MCP Tool

## 触发条件
- 用户请求 "新增 MCP tool" / "添加新的工具"
- 需要扩展某个 MCP Server 的能力

## 标准化流程

### 1. 确认目标
- 明确 Tool 所属的 MCP Server
- 确认 Tool 名称（snake_case，动词在前）

### 2. 实现步骤

#### Step 1: 在对应模块的 `tools.py` 中新增 Tool 函数
```python
async def new_tool_name(param1: str, param2: int = 10) -> dict:
    """Tool 描述 — 一句话说明功能
    
    Args:
        param1: 参数1 说明
        param2: 参数2 说明，默认 10
    
    Returns:
        {"status": "ok", "data": {...}} 或 {"status": "error", "error": "..."}
    """
    try:
        # 1. 参数校验
        if not param1:
            return {"status": "error", "error": "param1 is required"}
        
        # 2. 业务逻辑
        result = await datasource.do_something(param1, param2)
        
        # 3. 返回结构化结果
        return {"status": "ok", "data": result}
    except Exception as e:
        logger.error(f"[{MODULE_NAME}] new_tool_name failed: {e}")
        return {"status": "error", "error": str(e)}
```

#### Step 2: 在 `server.py` 中注册 Tool
```python
mcp.add_tool(new_tool_name)
```

#### Step 3: 更新 `CLAUDE.md` 的接口规范
- 添加参数表格
- 添加返回值示例

#### Step 4: 编写测试用例
- `tests/test_{module}.py` 中新增至少 2 个测试用例

#### Step 5: 更新模块 `mock_data/` 如需要

### 3. 自检清单
- [ ] Tool 名称符合 snake_case 规范
- [ ] 所有参数有类型注解
- [ ] 返回值含 status/data/error 字段
- [ ] try/except 包裹业务逻辑
- [ ] 至少 2 个测试用例
- [ ] CLAUDE.md 已更新

### 4. 验证
```bash
# 启动 MCP Server 并测试新 Tool
docker-compose up -d {server_name}
bash tools/scripts/test_mcp.sh
```
