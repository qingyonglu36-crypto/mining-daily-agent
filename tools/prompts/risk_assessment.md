# ⚠️ 风险提示生成规则

## 自动检测规则

在合并新闻、储量、价格数据后，自动扫描以下风险信号：

### 1. 价格波动风险
```
触发条件:
  - 单日涨跌幅 > 5%
  - 30 日涨跌幅 > 15%
  - 30 日波动率 > 20%

输出模板:
  "{commodity} 价格近 {days} 天 {direction} {change_pct}%，波动率 {volatility}%，建议关注。"
```

### 2. 政策变动风险
```
触发条件:
  - 新闻标题/正文匹配关键词: ["ban", "restrict", "export control", "禁令", "限制", "制裁", "关税", "tax", "tariff"]
  - 新闻标题/正文匹配关键词: ["FIRB", "approval", "审批", "许可"]
  
输出模板:
  "{country/region} {policy_type} 政策变动可能影响 {entity} 的 {aspect}。详见: {news_link}"
```

### 3. 储量风险
```
触发条件:
  - Inferred 占比 > 50% (总资源量中推断级占比过高)
  - 报告年份 > 3 年 (数据过时)
  - 品位低于行业平均

输出模板:
  "{project_name} 推断级资源占比 {inferred_pct}%，资源置信度较低。报告日期 {report_date}，距今 {years} 年。"
```

### 4. 数据缺失风险
```
触发条件:
  - 某个 MCP Server 返回 error 或超时
  - PDF 解析失败 (needs_human_review = true)
  - 新闻搜索返回 0 结果

输出模板:
  "⚠️ {data_type} 数据不可用 ({reason})，相关分析已跳过。建议后续手动补全。"
```

### 5. ESG 风险
```
触发条件:
  - 新闻关键词匹配: ["environmental", "pollution", "community", "protest", "环境", "污染", "社区", "抗议"]
  - 新闻关键词匹配: ["tailings dam", "accident", "尾矿", "事故"]

输出模板:
  "检测到 {project/company} 相关 ESG 事件，可能影响项目进度或社会许可。详见: {news_link}"
```

## 风险等级定义

| 等级 | 符号 | 定义 | 示例 |
|------|------|------|------|
| 🔴 高 | HIGH | 已确认的负面影响，可能严重影响投资决策 | 政府颁布出口禁令、矿区发生安全事故 |
| 🟡 中 | MEDIUM | 潜在风险，需持续关注 | 价格连续下跌 10%、审批延迟 |
| 🟢 低 | LOW | 常规波动或轻微不确定性 | 价格小幅波动、常规政策更新 |

## 综合风险评级

```
if 任何 HIGH → "🔴 高风险"
elif 至少有 2 个 MEDIUM → "🟡 中风险"  
elif 至少有 1 个 MEDIUM → "🟡 关注"
else → "🟢 低风险"
```
