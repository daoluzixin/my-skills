import argparse
import json
import os
import sys

def load_json(path):
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"Failed to load {path}: {str(e)}"}
    return None

def main():
    parser = argparse.ArgumentParser(description="Context Manager for CatPaw Agents")
    parser.add_argument("--task", required=True, help="Current task name (e.g., datasource-exploration)")
    parser.add_argument("--workspace", required=True, help="Absolute path to the requirement workspace")
    parser.add_argument("--input", required=False, help="User natural language input or ad-hoc params")
    
    args = parser.parse_args()
    
    context = {
        "task": args.task,
        "workspace": args.workspace,
        "mode": "auto",
        "user_input": args.input
    }

    # 1. Load Config
    config_path = os.path.join(args.workspace, "config.json")
    config = load_json(config_path)
    if config:
        context["config"] = config
    
    # 2. Define Upstream Dependencies (Task -> Required Artifacts)
    # Map task names to their required intermediate files
    dependency_map = {
        "datasource-exploration": ["extracted_requirements.json"],
        "lineage-impact-analysis": ["datasource-exploration.json"],
        "etl-logic-design": ["model_design.json", "datasource-exploration.json", "data-quality-report.json"],
        "tech-plan-publish": ["model_design.json", "etl_logic.json", "metric_coverage_report.json"]
    }
    
    # 3. Load Upstream Artifacts
    intermediate_dir = os.path.join(args.workspace, "intermediate")
    required_files = dependency_map.get(args.task, [])
    
    artifacts = {}
    for file_name in required_files:
        file_path = os.path.join(intermediate_dir, file_name)
        data = load_json(file_path)
        if data:
            key = file_name.replace(".json", "").replace("-", "_")
            artifacts[key] = data
            
    context["artifacts"] = artifacts

    # 4. Handle Ad-hoc Mode (User Input Override)
    if args.input:
        context["mode"] = "adhoc"
        # In a real scenario, we might parse the input to mock artifacts
        # For now, we just pass it through for the Agent to handle
    
    # Output JSON to stdout
    print(json.dumps(context, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
