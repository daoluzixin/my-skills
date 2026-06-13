<!--
# ⚠️ 核心生成规则 (CRITICAL)
1.  **逻辑执行**：你必须像一个"模板渲染引擎"一样工作。遇到 `{% if ... %}` 语法时，请执行判断，**绝对不要**将这些代码行输出到最终文档中。
2.  **只输出结果**：最终回复中只能包含渲染后的 Markdown 内容，绝对不要包含任何变量定义或逻辑说明。!!!!

# 逻辑变量定义 (Logic Check)
在生成前，先计算以下布尔值（不要输出）：
- `IS_NEW` = (requirement_category 包含 "new_model")
- `IS_ITERATION` = (requirement_category 包含 "iteration_model")
- `IS_MIXED` = (IS_NEW 和 IS_ITERATION 同时为 True，或场景涉及"新增上游+修改下游")
- `IS_DATASET` = (delivery_format 包含 "dataset")
- `IS_HIVE` = (delivery_format 包含 "hive_table")

-->

# 1. 方案概览
- **需求类型**：{requirement_category}
- **交付形式**：{delivery_format} <!-- 选项：Hive表 / 数据集 -->
- **涉及模型**：{table_list}
- **期望到岗**：{delivery_time} <!-- 格式：YYYY-MM-DD 或 T+1 10:00 -->
- **核心风险**：{risk_points} <!-- 关注：数据量级过大、依赖链路过长、权限缺失等风险 -->

# 2. 资产定义与逻辑映射


## 2.1 字段逻辑映射表
<!-- 
  ⚠️ **字段映射规范 (基于 datasource-explorer)**:
  1. **来源表选择 (Table Selection)**:
     - **主表 (Main Table)**: 优先选择覆盖率高、层级规范 (DWD/DWS/AGGR) 的表。
     - **辅助表 (Aux Table)**: 仅在主表缺失字段时引入，优先选择维度表 (dim_)。
     - **红线**: 禁止直接依赖 ODS 层 (origindb) 或 临时表 (tmp_)，除非无其他来源。
  2. **加工逻辑 (Field Mapping)**:
     - **Direct**: 直接映射 (如 `user_id` -> `user_id`)。
     - **Join**: 关联获取 (如 `poi_id` -> `dim_poi.poi_name`)，需注明关联键。
     - **Transform**: 逻辑加工 (如 `CASE WHEN`, `SPLIT`)，需用自然语言描述。
     - **Aggregate**: 聚合计算 (如 `SUM`, `COUNT DISTINCT`)。
-->
| 字段名 | 类型 | 业务含义 | **来源表** | **来源字段** | **加工逻辑** |
|--------|------|----------|------------|--------------|--------------|
| {field_name_cn} | {field_type} | {business_meaning} | {source_table} | {source_field} | {mapping_logic} |
{% endif %}

{% if IS_DATASET %}

## 2.2 指标逻辑映射表

| 指标名称 | 指标ID | 指标描述 | 计算逻辑 | **来源表** | **来源字段** | 备注 |
|----------|--------|----------|----------|------------|--------------|------|
| {metric_name} | {metric_id} | {metric_desc} | {calculate_logic} | {source_table} | {source_field} | {remark} |
<!-- 
  ⚠️ **指标定义规范**:
  1. **来源表**: 必须精确到 `库名.表名`，优先复用 DWS/DWD 层已有指标。
  2. **计算逻辑**: 明确聚合方式 (Sum/Count/Avg/Max/Min) 和 去重策略 (Pre-Aggregation/Bitmap/明细ID)。
  3. **元数据复用**: 若复用现有指标，填写 `metric_id`；若为新指标，标记 [待注册]。
-->

## 2.3 维度逻辑
| 维度名称 | 维度ID | 维度取值 | **来源表** | **来源字段** |
|----------|--------|----------|------------|--------------|
| {dim_name} | {dim_id} | {dim_values} | {source_table} | {source_field} |

<!-- 
  ⚠️ **维度定义规范**:
  1. **来源表**: 对于新增的维度，必须优先关联标准维度表 (dim_xxx)，避免从事实表直接提取维度属性。
  2. **枚举值**: 对于枚举型维度，列举核心枚举值 (如: 1=有效, 0=无效)。
-->

{% endif %}

## 2.4 数据源
| 数据源名称 | 数据到岗时间 | 是否需要权限申请与接入 | 备注 |
|------------|--------------|------------------------|------|
| {datasource_name} | {ready_time} | {need_access} | {remark} |
<!-- 
  ⚠️ **数据源探查结论**:
  - 基于 `datasource-exploration.json` 填写。
  - **备注**: 标注表的层级 (DWD/DWS等) 和 核心粒度。
  - **权限**: 若表不在当前项目空间，需标记 "需要申请"。

  ⚠️ **数据源探查执行规则 (Datasource Exploration Rules)**:
  
  【探查模式选择】
  - **完整模式**: 当需求文档未明确指定表名时，执行完整探查流程
  - **快速模式**: 当用户已提供具体表名清单时，仅做验证和血缘分析
  
  【三阶段漏斗式搜索策略】
  Phase 1 - 寻找"完美宽表":
    - 使用 search_best_coverage_table 搜索高覆盖率表（>80%）
    - 优先选择 Topic/Aggr/DWD 层表
    - ⚠️ 红线：检查表名是否包含业务限定词（如"KA"、"特定城市"等）
           除非需求明确提及，否则跳过业务子集表
  Phase 2 - 锚定"核心事实表":
    - 当 Phase 1 未找到高覆盖宽表时触发
    - 通过表名/指标名搜索 DWD/AGGR 层核心事实表
    - 标记已覆盖字段，将缺失字段传递给 Phase 3
  Phase 3 - 补全"维表":
    - 对缺失字段使用 get_hive_column_search 搜索
    - 优先选择 dim_ 或 _dd 结尾的维度表
    - ⚠️ 约束：字段名必须使用PRD原文，禁止简化
    - 
  【分层依赖铁律】
  数据流转链路: ODS → DWD → DWS → ADS
                     ↓
                   DIM (可被所有层依赖)
  
  禁止越级依赖:
  - DWS 不能直接依赖 ODS
  - ADS 不能直接依赖 ODS
  - DWD/DIM 不能依赖 DWS/ADS
  - 辅助表只能和主表是同一层或下一层，不允许跨层关联
-->

---

# 3. 模型设计详情
{% if IS_NEW or IS_MIXED %}
## 3.1 新增模型 DDL列表
<!-- ⚠️ 包含上游依赖表或新建的目标表 -->
<!-- 
  **DDL 生成规范 (参考 new-model.md)**:
  1. **命名规范**: 表名需符合 `{层级}_{业务域}_{业务过程}_{粒度}` (如 dwd_waimai_order_di)。
  2. **字段标准**: 字段名必须经过词根标准化 (禁止拼音)，如 `poi_id` 而非 `shangjia_id`。
  3. **完整性**: 必须包含中文注释 (COMMENT)、分区定义 (PARTITIONED BY dt) 和存储格式 (STORED AS ORC)。
  4. **模型模式**: 
     - 若为多维模型 (Multidimensional): 仅保留维度主键。
     - 若为冗余模型 (Redundant): 包含维度主键 + 常用维度属性。
-->
```sql
{ddl_script}
```
{% endif %}

{% if IS_ITERATION or IS_MIXED %}
## 3.2 变更模型 DDL列表

<!-- ⚠️ 包含目标表的全量 DDL ，无论是新增还是迭代，统一使用 CREATE TABLE 逻辑 -->
<!-- **变更说明**: 若是迭代模式，请在 DDL 注释中标记出 [NEW] 或 [MODIFIED] 的字段 -->

```sql
{modified_table_ddl}
```
{% endif %}

---

# 4. ETL 开发实施
<!-- 
    ⚠️ **ETL 逻辑描述指南 (基于 sub-agents：sql-assemble)**:
    请按以下结构描述，不要只列出 SQL：
    1. **字段映射逻辑**:
       - **直接映射**: `a.user_id` (来源主表)
       - **关联获取**: `b.poi_name` (来源 dim_poi，关联键 poi_id)
       - **逻辑转换**: `CASE WHEN...` 或 `SPLIT(...)` (需用自然语言解释业务含义)
    2. **关联 (JOIN) 策略**:
       - 明确 JOIN 类型 (默认 LEFT JOIN) 和关联条件。
       - 风险提示: 是否存在 1:N 膨胀风险？是否需要 MapJoin？
    3. **去重与聚合策略 (Distinct Strategy)**:
       - **Pre-Aggregation**: "使用 GROUP BY / COUNT(DISTINCT) 在 ETL 中预聚合"
       - **Bitmap Acceleration**: "生成 Bitmap 中间对象 (TO_BITMAP) 以加速查询"
       - **Lazy Evaluation**: "明细透传，保留 ID，由下游按需去重"
    4. **多层级处理 (若涉及)**:
       - 按层级描述流转：转换层 (清洗/计算) -> 透传层 (冗余/补全)。
  -->
## 4.1 关键逻辑与依赖
- **上游依赖**：{upstream_dependencies} <!-- 若有新增表，或新增表的字段，请明确指出 -->
- **核心加工逻辑**：
  {etl_logic_description}

## 4.2 历史数据初始化
- **初始化策略**：{init_strategy} <!-- 选项：重跑近1年 / 仅上线后生效 / 补录历史分区 -->
- **回溯范围**：{backfill_range}

## 4.3 血缘依赖图谱
```mermaid
{lineage_diagram}
```
<!-- ⚠️ 生成规范：包含所有涉及的源表(Source)和目标表(Target)，清晰展示数据流向 -->

# 5. 质量与运维保障

## 5.1 DQC 监控配置
| 监控对象 | 规则类型 | 阈值 | 阻断策略 |
|----------|----------|------|----------|
| {table_name} | {rule_type} | {threshold} | {strategy} |
<!-- 规则类型示例：主键唯一性、非空检查、行数波动、值域范围 -->

{% if IS_NEW %}
## 5.2 数据产出SLA

- **数据到岗时间**：{delivery_time}
- **SLA承诺**：{sla_commitment}
{% endif %}
<!-- 【章节结束】以上为全部章节，禁止添加其他子章节内容 -->