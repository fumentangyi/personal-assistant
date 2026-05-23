"""
main.py — DeepSeek 对话主循环
个人语义理解助手的核心入口：API 集成、语义分析串联、记忆更新、反馈闭环。
"""

import sys
import os
import argparse
from openai import OpenAI

from analyzer import analyze  # 语义分析函数
from memory_engine import MemoryEngine  # 记忆引擎
from feedback import detect_feedback  # 反馈意图检测


class DeepSeekClient:
    """DeepSeek API 客户端，封装聊天请求与自动重试。"""

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com",
                 model: str = "deepseek-chat") -> None:
        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url)

    def chat(self, messages: list[dict], system_prompt: str = "") -> str:
        """发送聊天请求，失败自动重试最多 3 次。"""
        payload = []
        if system_prompt:
            payload.append({"role": "system", "content": system_prompt})
        payload.extend(messages)

        for attempt in range(1, 4):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model, messages=payload)
                return resp.choices[0].message.content or ""
            except Exception as e:
                if attempt == 3:
                    return f"[API 请求失败，已重试 3 次: {e}]"
                print(f"  [重试 {attempt}/3] {e}")


class ConversationLoop:
    """对话主循环：输入 → 分析 → 记忆 → 反馈 → 生成 → 更新。"""

    WELCOME = """
+==========================================+
|     Semantic Mind — 个人语义理解助手      |
|     我在这里倾听，理解真实的你            |
|     /help 查看命令  /quit 退出            |
+==========================================+"""

    def __init__(self, api_key: str, memory_path: str = "./memory.json") -> None:
        self.client = DeepSeekClient(api_key)
        self.memory = MemoryEngine(memory_path)
        self.history: list[dict] = []
        self._last_pending_id: str | None = None  # 最近一条待确认推测的 ID

    def run(self) -> None:
        """主循环，Ctrl+C 优雅退出。"""
        print(self.WELCOME)
        try:
            while True:
                user_input = input("\n> ").strip()
                if not user_input:
                    continue
                if user_input.lower() in ("/quit", "/exit", "quit", "exit"):
                    self._shutdown()
                    break
                if user_input == "/help":
                    self._show_help()
                    continue
                if user_input == "/memory":
                    self._show_memory()
                    continue

                # 1. 语义分析（含记忆上下文）
                mem_ctx = self.memory.get_context_for_prompt()
                analysis = analyze(user_input, mem_ctx)

                # 2. 更新记忆（需在构建 system prompt 前，确保上下文最新）
                self._update_memory(analysis)

                # 3. 反馈闭环：检测用户是否在确认/否定上一轮的待确认推测
                self._update_feedback(user_input)

                # 4. 构建 system prompt
                system_prompt = self._build_system_prompt(analysis)

                # 5. DeepSeek 生成回复
                self.history.append({"role": "user", "content": user_input})
                reply = self.client.chat(self.history, system_prompt)
                self.history.append({"role": "assistant", "content": reply})

                # 6. 显示回复
                print(f"\n{reply}")

        except KeyboardInterrupt:
            print()
            self._shutdown()

    def _build_system_prompt(self, analysis: dict) -> str:
        """从三层分析结果构建 system prompt。"""
        L1 = analysis.get("layer1", {})
        L2 = analysis.get("layer2", {})
        L3 = analysis.get("layer3", {})

        intent = L1.get("intent", "unknown")
        emotion = L1.get("emotion", {})
        emotion_str = f"{emotion.get('primary','?')}(强度{emotion.get('intensity','?')})"
        action = L3.get("action", "answer")
        style = L3.get("style", {})
        verbosity = style.get("verbosity", "concise")
        angle = style.get("angle", "neutral")
        tone = style.get("tone", "neutral")

        mem_ctx = self.memory.get_context_for_prompt()

        return f"""你是用户的个人AI助手。你的核心目标是深度理解用户，而不是简单回答问题。

[记忆中的用户]
{mem_ctx if mem_ctx else "（初次交流，尚无用户记忆）"}

[本轮分析]
意图类型: {intent}
情绪状态: {emotion_str}
行动建议: {action}
回复风格: {verbosity} / {angle} / {tone}

[回应指南]
- 根据行动建议决定：直接回答/先追问/帮规划/确认理解
- {verbosity}模式：{"保持精炼" if verbosity == "concise" else "可以深入展开"}
- 语气：{"温暖共情" if tone == "warm" else "理性分析" if tone == "analytical" else "自然中性"}
- 如果用户意图是exploration而信息不足，先追问澄清再给建议
- 注意观察可以存入长期记忆的信息（用户偏好、目标、行为模式）
- 用自然的中文回应，不要套模板"""

    def _update_memory(self, analysis: dict) -> None:
        """从分析结果中提取信息并更新记忆，记录最近 pending_id 供反馈闭环使用。"""
        L2 = analysis.get("layer2", {})
        extracted = L2.get("extracted_info", [])

        for item in extracted:
            t = item.get("type", "")
            content = item.get("content", "")
            if not content:
                continue
            if t == "fact":
                self.memory.add_fact(content)
            elif t == "preference":
                self.memory.add_preference(content)
            elif t == "goal":
                self.memory.add_goal(content)
            elif t == "pattern_candidate":
                self._last_pending_id = self.memory.add_pending(content, "pattern")

        self.memory.increment_rounds()
        self.memory.save()

    def _update_feedback(self, user_input: str) -> None:
        """检测用户反馈意图，对最近一条 pending 执行确认或丢弃。"""
        if self._last_pending_id is None:
            return
        feedback = detect_feedback(user_input)
        fb_type = feedback.get("type", "")
        if fb_type == "approve":
            self.memory.promote(self._last_pending_id)
            self._last_pending_id = None
        elif fb_type == "disapprove":
            self.memory.discard(self._last_pending_id)
            self._last_pending_id = None

    def _show_help(self) -> None:
        print("""
命令:
  /help    - 显示此帮助
  /memory  - 查看当前记忆
  /quit    - 退出对话
直接输入文字开始对话。""")

    def _show_memory(self) -> None:
        ctx = self.memory.get_context_for_prompt()
        summary = self.memory.summarize()
        print(f"\n[记忆概况] {summary}")
        if ctx:
            print(ctx)

    def _shutdown(self) -> None:
        print("  保存记忆中...")
        self.memory.save()
        print(f"  记忆已保存至 {self.memory._path}")
        print("  再见。\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Semantic Mind - 个人语义理解助手")
    parser.add_argument("api_key", nargs="?", default=None,
                        help="DeepSeek API Key（或通过 DEEPSEEK_API_KEY 环境变量）")
    parser.add_argument("--memory", default="./memory.json",
                        help="记忆文件路径（默认 ./memory.json）")
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        print("请提供 DeepSeek API Key:")
        print("  python main.py YOUR_API_KEY")
        print("  或设置环境变量 DEEPSEEK_API_KEY")
        sys.exit(1)

    loop = ConversationLoop(api_key, args.memory)
    loop.run()


if __name__ == "__main__":
    main()
