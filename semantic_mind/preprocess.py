"""
preprocess.py — semantic_mind 前置分析桥接脚本
用法: python preprocess.py "用户输入文本" [--memory path] [--update]
输出: JSON 结构化分析结果到 stdout
"""

import sys
import json
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from memory_engine import MemoryEngine
from analyzer import analyze


def main():
    args = sys.argv[1:]
    if not args:
        print(json.dumps({"error": "请提供用户输入文本"}, ensure_ascii=False))
        sys.exit(1)

    text = args[0]
    memory_path = "./memory.json"
    do_update = False

    for i, a in enumerate(args[1:], 1):
        if a == "--memory" and i + 1 < len(args):
            memory_path = args[i + 1]
        elif a == "--update":
            do_update = True

    # 加载记忆
    memory = MemoryEngine(memory_path)
    mem_ctx = memory.get_context_for_prompt()

    # 语义分析
    analysis = analyze(text, mem_ctx)

    # 提取信息并更新记忆
    updated = []
    if do_update:
        L2 = analysis.get("layer2", {})
        for item in L2.get("extracted_info", []):
            t, c = item.get("type", ""), item.get("content", "")
            if t == "fact":
                memory.add_fact(c)
            elif t == "preference":
                memory.add_preference(c)
            elif t == "goal":
                memory.add_goal(c)
            elif t == "pattern_candidate":
                memory.add_pending(c, "pattern")
            updated.append({"type": t, "content": c})
        memory.increment_rounds()
        memory.save()

    # 输出
    output = {
        "input": text,
        "layer1": analysis["layer1"],
        "layer2": {
            "extracted_info": analysis["layer2"]["extracted_info"],
            "has_relevant_memory": analysis["layer2"].get("has_relevant_memory", bool(mem_ctx)),
        },
        "layer3": analysis["layer3"],
        "memory_summary": memory.summarize(),
        "memory_context": mem_ctx,
        "updated": updated,
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
