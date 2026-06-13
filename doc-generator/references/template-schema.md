# 模板字段规范

## 技术方案模板字段

### 必填字段

| 字段                 | 类型   | 说明                           |
| -------------------- | ------ | ------------------------------ |
| requirement_category | string | 需求分类（hive_table/dataset） |
| delivery_format      | string | 交付形式                       |
| business_background  | string | 业务背景                       |
| requirement_purpose  | string | 需求目的                       |
| data_usage           | string | 数据用途                       |
| business_domain      | string | 业务领域          

### 条件必填字段

**如果 requirement_category = "new_model"**：

- table_name：表名
- layer：分层
- ddl_script：DDL 脚本
- lineage_diagram：血缘关系图

**如果 requirement_category = "iteration_model"**：

- target_table_name：目标表名
- field_name_en：新增字段英文名
- etl_logic：修改后的 ETL 逻辑

### 可选字段

| 字段           | 类型   | 说明         |
| -------------- | ------ | ------------ |
| delivery_time  | string | 数据到岗时间 |
| sla_commitment | string | SLA 承诺     |
| rule_type      | string | DQC 规则类型 |

---

## 澄清文档模板字段

### 必填字段

| 字段                | 类型   | 说明         |
| ------------------- | ------ | ------------ |
| requirement_link    | string | 原始需求链接 |
| business_background | string | 业务背景     |
| data_usage          | string | 数据用途     |

### 可选字段

| 字段                   | 类型   | 说明            |
| ---------------------- | ------ | --------------- |
| reusable_asset_name    | string | 可复用资产名称  |
| similarity_score       | number | 相似度（0-100） |
| clarification_question | string | 澄清问题        |
| risk_point             | string | 风险点          |

---

## 字段值规范

### requirement_category

- `hive_table`：Hive 表
- `dataset`：数据集

### delivery_format

- `hive_table`：Hive 表
- `dataset`：数据集

### layer

- `ODS`：操作数据层
- `DWD`：数据仓库明细层
- `DWS`：数据仓库汇总层
- `ADS`：应用数据层

### field_type

- `BIGINT`：长整数
- `DECIMAL`：小数
- `DOUBLE`：浮点数
- `STRING`：字符串
- `BOOLEAN`：布尔值
- `TIMESTAMP`：时间戳

### metric_type

- `原子指标`：基础指标
- `计算指标`：四则运算
- `复合指标`：多个指标组合

---

## 完整示例

### PRD 字段示例

```json
{
  "requirement_category": "dataset",
  "delivery_format": "dataset",
  "business_background": "需要构建流量看板",
  "requirement_purpose": "实时监控平台流量",
  "data_usage": "BI 看板展示",
  "business_domain": "流量分析",
  "metric_name": "PV",
  "metric_type": "原子指标",
  "dimension_name": "日期",
  "metric_dimension_matrix": "PV 按日期维度下钻"
}
```

### 技术方案字段示例

```json
{
  "requirement_category": "new_model",
  "delivery_format": "hive_table",
  "business_background": "需要构建流量看板",
  "table_name": "dws_traffic_daily",
  "layer": "DWS",
  "ddl_script": "CREATE TABLE dws_traffic_daily (...)",
  "lineage_diagram": "dwd_traffic → dws_traffic_daily",
  "delivery_time": "每日 09:00",
  "sla_commitment": "99.9% 可用性"
}
```
