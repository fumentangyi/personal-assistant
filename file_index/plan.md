# 文件索引资料库 — 项目计划

## 目标

建立一个文件索引，让 AI Agent 在读取文件时自动记录路径+描述，后续直接从索引定位，不再层层翻目录。

## 核心思路

每次 `read_file` / `write_file` / `search_files` 后，自动（或手动触发）将文件信息写入索引。索引是结构化 JSON，key 是文件路径，value 包含描述、标签、时间戳等。

## 方案

### 方案 A：静态索引（手动维护）
- 每个项目一个 `file_index.json`
- 手动执行 `index_project` 命令扫描项目生成索引
- 每次读文件后手动追加记录
- 优点：简单，可控
- 缺点：依赖手动维护，容易过时

### 方案 B：Skill 驱动的约定（推荐）
- 创建一个 skill：`file-index`
- 约定：每次 `read_file` 重要文件时，顺便 `patch` 追加索引条目
- 索引文件放在项目根目录：`.hermes_file_index.json`
- 格式：`{ "路径": { "description": "描述", "tags": ["标签"], "updated": "时间" } }`
- 优点：融入现有工作流，不引入新工具
- 缺点：需要我自觉执行

### 方案 C：独立脚本
- Python 脚本 `build_index.py`，扫描指定目录生成索引
- 支持增量更新（只扫描变更文件）
- 脚本存放于 `C:\Users\32796\Documents\个人助理\file_index\`
- 优点：自动化程度高
- 缺点：需要维护脚本

## 推荐：B + C 组合

1. 创建 `file-index` skill，定义索引格式和使用约定
2. 创建 `build_index.py` 脚本，用于全量/增量扫描
3. 每个项目根目录放 `.hermes_file_index.json`
4. 约定：每次读文件时，如果该文件尚未在索引中，追加条目

## 索引格式

```json
{
  "project": "项目名",
  "files": {
    "相对路径": {
      "description": "一句话描述",
      "tags": ["标签1", "标签2"],
      "role": "入口|配置|核心逻辑|工具|测试|文档|数据",
      "updated": "2026-05-21T15:30:00"
    }
  }
}
```

## 实施步骤

1. 创建 `file-index` skill
2. 创建 `build_index.py` 扫描脚本
3. 先在 `court_agent` 项目试运行，生成索引
4. 验证效果

## 先做哪个项目？

- [ ] court_agent (C:/Users/32796/Documents/New project/)
- [ ] semantic_mind (C:/Users/32796/Documents/个人助理/semantic_mind/)
- [ ] personal_ai_assistant
- [ ] Numerologist_skills (C:\mingli)

---

确认后我来实现。
