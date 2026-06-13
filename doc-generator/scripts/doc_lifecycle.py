#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档生命周期管理器 (Doc Lifecycle Manager)

功能：统一处理文档的创建、更新和元数据管理。
核心能力：
1. 模板渲染：支持变量替换和条件区块
2. 元数据管理：自动处理 Markdown 的 YAML Frontmatter
3. 结构验证：检查必需章节和占位符
4. 生命周期：Create, Update, Inspect

依赖：标准库 (json, os, sys, re, datetime, argparse)
"""

import json
import os
import re
import sys
import argparse
from datetime import datetime

# ==================== 配置常量 ====================

# 定义各种文档类型的必需章节
REQUIRED_SECTIONS = {
    "prd_draft": [
        "需求概述",
        "数据需求",
        "数据源方案"
    ],
    "tech_plan": [
        "数据模型设计",
        "ETL逻辑",
        "数据质量设计"
    ],
    "clarification": [
        "需求概述",
        "澄清问题",
        "确认事项"
    ],
    "mrd": [
        "需求概述",
        "数据定义澄清",
        "重点确认事项"
    ]
}

# ==================== Frontmatter 处理 ====================

def parse_frontmatter(content):
    """解析 Markdown 的 YAML Frontmatter"""
    yaml_pattern = r'^---\n(.*?)\n---\n'
    match = re.search(yaml_pattern, content, re.DOTALL)
    if match:
        yaml_str = match.group(1)
        body = content[match.end():]
        metadata = {}
        for line in yaml_str.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                metadata[key.strip()] = value.strip()
        return metadata, body
    return {}, content

def dump_frontmatter(metadata, body):
    """生成带有 YAML Frontmatter 的 Markdown"""
    yaml_lines = ["---"]
    for k, v in metadata.items():
        yaml_lines.append(f"{k}: {v}")
    yaml_lines.append("---\n")
    return "\n".join(yaml_lines) + body

# ==================== 模板渲染逻辑 ====================

def load_template(workspace, template_name):
    """
    加载模板文件
    兼容性增强版：支持多种路径范式和目录结构
    """
    # 1. 基础路径准备
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.abspath(os.path.join(script_dir, "../../../.."))
    cwd = os.getcwd()
    
    # 2. 定义搜索根目录 (优先级从高到低)
    search_roots = [
        workspace,      # 项目工作区
        repo_root,      # 代码库根目录
        cwd,            # 当前工作目录
        script_dir      # 脚本所在目录
    ]
    
    # 3. 预处理 template_name
    # 如果传入的是完整路径，尝试提取文件名作为备选
    base_name = os.path.basename(template_name)
    
    # 4. 定义相对路径模式
    # {name} 会被替换为 template_name 或 base_name
    patterns = [
        ".catpaw-custom/templates/{name}",           # 用户自定义层 (最高优)
        ".catpaw/templates/{name}",                  # 系统标准层
        "templates/{name}",                          # 简化路径
        "{name}"                                     # 直接路径
    ]
    
    # 5. 组合爆炸搜索
    tried_paths = []
    
    # 策略 A: 直接使用传入的 template_name (可能是绝对路径或相对路径)
    if os.path.isabs(template_name) and os.path.exists(template_name):
        return open(template_name, 'r', encoding='utf-8').read()
        
    # 策略 B: 遍历根目录 + 模式匹配
    # 先尝试原始名称，再尝试仅文件名
    names_to_try = [template_name]
    if base_name != template_name:
        names_to_try.append(base_name)
        
    for name in names_to_try:
        for root in search_roots:
            for pattern in patterns:
                try:
                    rel_path = pattern.format(name=name)
                    full_path = os.path.join(root, rel_path)
                    # 规范化路径，去除 .. 等
                    full_path = os.path.normpath(full_path)
                    
                    if full_path not in tried_paths:
                        tried_paths.append(full_path)
                        if os.path.exists(full_path):
                            # print(f"✅ Found template at: {full_path}") # Debug
                            with open(full_path, 'r', encoding='utf-8') as f:
                                return f.read()
                except Exception:
                    continue

    # print(f"❌ Template not found. Tried: {json.dumps(tried_paths, indent=2)}") # Debug
    return None

def render_content(template_content, data):
    """
    渲染内容：
    1. 处理条件区块 <!-- SECTION: key --> ... <!-- END_SECTION -->
    2. 替换变量 {key}
    """
    content = template_content

    # 1. 处理条件区块
    # 逻辑：如果 data 中存在 key 且为 True (或非空)，则保留区块；否则删除
    
    # 兼容两种格式：
    # A. <!-- SECTION: key --> content <!-- END_SECTION -->
    # B. {% if key %} content {% endif %}
    
    patterns = [
        r'<!-- SECTION: (\w+) -->(.*?)<!-- END_SECTION -->',
        r'{% if (\w+) %}(.*?){% endif %}'
    ]
    
    for pattern in patterns:
        def replace_section(match):
            key = match.group(1)
            inner_content = match.group(2)
            # 检查 data 中是否有该 key 且为真值
            if data.get(key):
                return inner_content
            return "" # 删除区块

        content = re.sub(pattern, replace_section, content, flags=re.DOTALL)

    # 2. 替换变量
    # 简单替换 {key}
    for key, value in data.items():
        if isinstance(value, (str, int, float)):
            content = content.replace(f"{{{key}}}", str(value))
        elif isinstance(value, list) and key.endswith("_table"):
            # 特殊处理：如果变量名以 _table 结尾且是列表，尝试格式化为 Markdown 表格
            # 这里简化处理，实际建议在 Agent 侧准备好 Markdown 字符串
            pass 

    return content

# ==================== 验证逻辑 ====================

def validate_document(content, doc_type):
    """验证文档结构"""
    errors = []
    warnings = []
    
    # 1. 检查文档是否为空
    if not content or not content.strip():
        errors.append("文档内容为空")
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    # 2. 检查必需章节
    required_sections = REQUIRED_SECTIONS.get(doc_type, [])
    missing_sections = []
    
    for section in required_sections:
        # 检查是否包含该章节（支持多种标题格式）
        if f"# {section}" not in content and f"## {section}" not in content and f"### {section}" not in content:
            missing_sections.append(section)
    
    if missing_sections:
        errors.append(f"缺少必需章节: {', '.join(missing_sections)}")
    
    # 3. 检查文档长度
    lines = content.strip().split('\n')
    if len(lines) < 5:
        warnings.append("文档内容过短，可能不完整")
    
    # 4. 检查是否有占位符未填充
    placeholders = ["{", "}", "[待补充]", "[TODO]"]
    unfilled_count = 0
    for placeholder in placeholders:
        unfilled_count += content.count(placeholder)
    
    if unfilled_count > 5:
        warnings.append(f"文档中有 {unfilled_count} 个未填充的占位符")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }

def validate_parameters(args):
    """验证命令行参数"""
    errors = []
    warnings = []
    checks = []
    
    # 1. 验证 workspace
    if not os.path.isdir(args.workspace):
        errors.append(f"workspace 目录不存在: {args.workspace}")
    else:
        checks.append(f"✅ workspace 目录存在: {args.workspace}")
    
    # 2. 验证 data_file
    if not os.path.isfile(args.data_file):
        errors.append(f"data_file 文件不存在: {args.data_file}")
    else:
        try:
            with open(args.data_file, 'r', encoding='utf-8') as f:
                json.load(f)
            checks.append(f"✅ data_file 是有效的JSON文件: {args.data_file}")
        except json.JSONDecodeError as e:
            errors.append(f"data_file JSON格式错误: {str(e)}")
        except Exception as e:
            errors.append(f"data_file 读取失败: {str(e)}")
    
    # 3. 验证 template
    if hasattr(args, 'template') and args.template:
        template_content = load_template(args.workspace, args.template)
        if not template_content:
            errors.append(f"template 文件找不到: {args.template}")
        else:
            checks.append(f"✅ template 文件存在: {args.template}")
    
    # 4. 验证 output (如果有的话)
    if hasattr(args, 'output') and args.output:
        if not args.output.endswith('.md'):
            warnings.append(f"output 文件名不以 .md 结尾: {args.output}")
        else:
            checks.append(f"✅ output 文件名有效: {args.output}")
    
    # 5. 验证 doc_type
    if hasattr(args, 'doc_type') and args.doc_type:
        valid_types = list(REQUIRED_SECTIONS.keys())
        if args.doc_type not in valid_types:
            errors.append(f"doc_type 无效: {args.doc_type}。必须是: {', '.join(valid_types)}")
        else:
            checks.append(f"✅ doc_type 有效: {args.doc_type}")
    
    # 6. 验证 metadata (如果有的话)
    if hasattr(args, 'metadata') and args.metadata:
        try:
            json.loads(args.metadata)
            checks.append(f"✅ metadata JSON格式正确")
        except json.JSONDecodeError as e:
            errors.append(f"metadata JSON格式错误: {str(e)}")
    
    # 7. 验证 target (如果有的话)
    if hasattr(args, 'target') and args.target:
        target_path = os.path.join(args.workspace, args.target)
        if not os.path.isfile(target_path):
            errors.append(f"target 文件不存在: {target_path}")
        else:
            checks.append(f"✅ target 文件存在: {target_path}")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "checks": checks
    }

# ==================== 核心动作 ====================

def action_create(args):
    """创建新文档"""
    # 0. 参数验证
    validation_result = validate_parameters(args)
    if not validation_result["valid"]:
        print("❌ Parameter Validation Failed:")
        for err in validation_result["errors"]:
            print(f"  ❌ {err}")
        for warn in validation_result["warnings"]:
            print(f"  ⚠️ {warn}")
        sys.exit(1)
    
    # 显示验证检查结果
    print("📋 Parameter Validation Checks:")
    for check in validation_result["checks"]:
        print(f"  {check}")
    
    # 1. 加载数据
    try:
        with open(args.data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Failed to load data file: {str(e)}")
        sys.exit(1)
    
    # 2. 加载模板
    template_content = load_template(args.workspace, args.template)
    if not template_content:
        print(f"❌ Error: Template '{args.template}' not found.")
        sys.exit(1)
    
    # 3. 渲染内容
    body = render_content(template_content, data)
    
    # 4. 验证内容
    validation = validate_document(body, args.doc_type)
    if not validation["valid"]:
        print("❌ Document Validation Failed:")
        for err in validation["errors"]:
            print(f"  - {err}")
        # 即使验证失败，如果只是警告，也可以选择继续，这里我们选择报错退出
        # 或者可以加一个 --force 参数
        if not args.force:
            sys.exit(1)
    
    if validation["warnings"]:
        print("⚠️ Document Validation Warnings:")
        for warn in validation["warnings"]:
            print(f"  - {warn}")
    
    # 5. 准备元数据
    metadata = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "template": args.template,
        "doc_type": args.doc_type,
        "last_sync": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    # 合并传入的额外元数据
    if args.metadata:
        try:
            extra_meta = json.loads(args.metadata)
            metadata.update(extra_meta)
        except:
            pass

    # 6. 生成最终文件
    full_content = dump_frontmatter(metadata, body)
    
    output_path = os.path.join(args.workspace, args.output)
    # 确保目录存在
    try:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
    except Exception as e:
        print(f"❌ Failed to create output directory: {str(e)}")
        sys.exit(1)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(full_content)
    except Exception as e:
        print(f"❌ Failed to write output file: {str(e)}")
        sys.exit(1)
    
    print(f"✅ Document created: {output_path}")

def action_update(args):
    """更新现有文档（保留元数据）"""
    # 0. 参数验证
    validation_result = validate_parameters(args)
    if not validation_result["valid"]:
        print("❌ Parameter Validation Failed:")
        for err in validation_result["errors"]:
            print(f"  ❌ {err}")
        for warn in validation_result["warnings"]:
            print(f"  ⚠️ {warn}")
        sys.exit(1)
    
    # 显示验证检查结果
    print("📋 Parameter Validation Checks:")
    for check in validation_result["checks"]:
        print(f"  {check}")
    
    target_path = os.path.join(args.workspace, args.target)
    if not os.path.exists(target_path):
        print(f"❌ Error: Target file '{target_path}' not found.")
        sys.exit(1)

    # 1. 读取现有文件和元数据
    try:
        with open(target_path, 'r', encoding='utf-8') as f:
            existing_content = f.read()
    except Exception as e:
        print(f"❌ Failed to read target file: {str(e)}")
        sys.exit(1)
    
    metadata, _ = parse_frontmatter(existing_content)
    
    # 2. 加载新数据
    try:
        with open(args.data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Failed to load data file: {str(e)}")
        sys.exit(1)
    
    # 3. 确定模板 (优先使用参数指定的，否则使用元数据中的)
    template_name = args.template or metadata.get("template")
    if not template_name:
        print("❌ Error: No template specified and none found in metadata.")
        sys.exit(1)
        
    template_content = load_template(args.workspace, template_name)
    if not template_content:
        print(f"❌ Error: Template '{template_name}' not found.")
        sys.exit(1)

    # 4. 渲染新内容
    new_body = render_content(template_content, data)
    
    # 5. 验证新内容
    doc_type = metadata.get("doc_type", "unknown")
    validation = validate_document(new_body, doc_type)
    if not validation["valid"] and not args.force:
        print("❌ Document Validation Failed:")
        for err in validation["errors"]:
            print(f"  - {err}")
        sys.exit(1)

    # 6. 更新元数据
    metadata["last_sync"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # 如果传入了新的元数据，也更新
    if args.metadata:
        try:
            extra_meta = json.loads(args.metadata)
            metadata.update(extra_meta)
        except:
            pass

    # 7. 保存
    full_content = dump_frontmatter(metadata, new_body)
    try:
        with open(target_path, 'w', encoding='utf-8') as f:
            f.write(full_content)
    except Exception as e:
        print(f"❌ Failed to write target file: {str(e)}")
        sys.exit(1)
        
    print(f"✅ Document updated: {target_path}")

def action_inspect(args):
    """读取文档元数据"""
    target_path = os.path.join(args.workspace, args.target)
    if not os.path.exists(target_path):
        print(json.dumps({"error": "File not found"}))
        sys.exit(1)
        
    with open(target_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    metadata, _ = parse_frontmatter(content)
    print(json.dumps(metadata, ensure_ascii=False, indent=2))

def action_validate(args):
    """验证命令行参数和文件"""
    # 参数验证
    validation_result = validate_parameters(args)
    
    print("=" * 60)
    print("📋 PARAMETER VALIDATION REPORT")
    print("=" * 60)
    
    # 显示所有检查
    print("\n✅ Passed Checks:")
    if validation_result["checks"]:
        for check in validation_result["checks"]:
            print(f"  {check}")
    else:
        print("  (none)")
    
    # 显示警告
    if validation_result["warnings"]:
        print("\n⚠️ Warnings:")
        for warn in validation_result["warnings"]:
            print(f"  ⚠️ {warn}")
    
    # 显示错误
    if validation_result["errors"]:
        print("\n❌ Errors:")
        for err in validation_result["errors"]:
            print(f"  ❌ {err}")
        print("\n" + "=" * 60)
        print("❌ VALIDATION FAILED")
        print("=" * 60)
        sys.exit(1)
    else:
        print("\n" + "=" * 60)
        print("✅ VALIDATION PASSED - All parameters are valid!")
        print("=" * 60)
        sys.exit(0)

# ==================== Main ====================

def main():
    parser = argparse.ArgumentParser(description="Doc Lifecycle Manager")
    subparsers = parser.add_subparsers(dest="action", help="Action to perform")

    # Create Command
    create_parser = subparsers.add_parser("create", help="Create a new document")
    create_parser.add_argument("--workspace", required=True)
    create_parser.add_argument("--data_file", required=True, help="JSON data file")
    create_parser.add_argument("--template", required=True, help="Template filename")
    create_parser.add_argument("--output", required=True, help="Output filename")
    create_parser.add_argument("--doc_type", required=True, help="Document type identifier")
    create_parser.add_argument("--metadata", help="JSON string of extra metadata")
    create_parser.add_argument("--force", action="store_true", help="Ignore validation errors")

    # Update Command
    update_parser = subparsers.add_parser("update", help="Update an existing document")
    update_parser.add_argument("--workspace", required=True)
    update_parser.add_argument("--target", required=True, help="Target file to update")
    update_parser.add_argument("--data_file", required=True, help="JSON data file with new content")
    update_parser.add_argument("--template", help="Override template filename")
    update_parser.add_argument("--metadata", help="JSON string of extra metadata to update")
    update_parser.add_argument("--force", action="store_true", help="Ignore validation errors")

    # Inspect Command
    inspect_parser = subparsers.add_parser("inspect", help="Inspect document metadata")
    inspect_parser.add_argument("--workspace", required=True)
    inspect_parser.add_argument("--target", required=True, help="Target file to inspect")

    # Validate Command
    validate_parser = subparsers.add_parser("validate", help="Validate command parameters")
    validate_parser.add_argument("--workspace", required=True)
    validate_parser.add_argument("--data_file", help="JSON data file")
    validate_parser.add_argument("--template", help="Template filename")
    validate_parser.add_argument("--output", help="Output filename")
    validate_parser.add_argument("--doc_type", help="Document type identifier")
    validate_parser.add_argument("--metadata", help="JSON string of extra metadata")
    validate_parser.add_argument("--target", help="Target file to validate")

    args = parser.parse_args()

    if args.action == "create":
        action_create(args)
    elif args.action == "update":
        action_update(args)
    elif args.action == "inspect":
        action_inspect(args)
    elif args.action == "validate":
        action_validate(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()