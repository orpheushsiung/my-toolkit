#!/usr/bin/env python3
"""
PreToolUse Hook：在 Claude 執行任何 Bash 指令前，先檢查是否包含危險操作。
危險指令 → deny（直接阻止）；可疑指令 → ask（跳確認框讓使用者決定）。
"""
import sys
import json
import re

# 危險指令清單（包含這些字串的指令會被直接阻止）
DANGEROUS_PATTERNS = [
    "rm -rf",
    "rm -r /",
    "dd if=",
    "mkfs",
    "> /dev/sda",
    "chmod -R 777 /",
    "sudo rm",
    "format c:",
    "del /f /s /q C:\\",
]

# 可疑但可能合法的指令（跳出確認框，讓使用者自己決定）
ASK_PATTERNS = [
    "git reset --hard",
    "git clean -fd",
    "git push --force",
    "DROP TABLE",
    "DELETE FROM",
]

SEGMENT_SPLIT = re.compile(r";|&&|\|\||\||\n")
POWERSHELL_RECURSE = re.compile(r"(?:^|\s)-r(?:ec\w*)?(?=\s|$)", re.IGNORECASE)
POWERSHELL_FORCE = re.compile(r"(?:^|\s)-fo\w*(?=\s|$)", re.IGNORECASE)
POWERSHELL_DELETE_NAMES = {"remove-item", "ri", "rm", "del", "erase", "rd", "rmdir"}
CMD_DELETE_NAMES = {"rd", "rmdir", "del", "erase"}
CHECKED_TOOLS = {"Bash", "PowerShell"}


def is_recursive_force_delete(command):
    """偵測 rm 的任意旗標組合（-rf、-fr、-r -f、--recursive --force）與 Remove-Item -Recurse -Force"""
    for segment in SEGMENT_SPLIT.split(command):
        tokens = segment.split()
        for index, token in enumerate(tokens):
            name = token.replace("\\", "/").rsplit("/", 1)[-1].lower()
            rest = tokens[index + 1:]
            if name == "rm":
                flags = [t for t in rest if t.startswith("-")]
                recursive = any(
                    f == "--recursive" or (not f.startswith("--") and any(c in f for c in "rR"))
                    for f in flags
                )
                force = any(
                    f == "--force" or (not f.startswith("--") and "f" in f)
                    for f in flags
                )
                if recursive and force:
                    return True
            if name in POWERSHELL_DELETE_NAMES:
                tail = " " + " ".join(rest)
                if POWERSHELL_RECURSE.search(tail) and POWERSHELL_FORCE.search(tail):
                    return True
            if name in CMD_DELETE_NAMES:
                switches = {t.lower() for t in rest if t.startswith("/")}
                if "/s" in switches and "/q" in switches:
                    return True
    return False


def output_decision(decision, reason):
    """依現行 Hook 規格輸出決策 JSON"""
    result = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,   # "allow" / "deny" / "ask"
            "permissionDecisionReason": reason
        }
    }
    print(json.dumps(result, ensure_ascii=False))

def main():
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")

    # 從 stdin 讀取 Claude Code 傳入的 JSON 資料
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        # 讀不到就讓 Claude 繼續執行
        sys.exit(0)

    # 取得要執行的指令
    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    # 只檢查 Bash 與 PowerShell 工具
    if tool_name not in CHECKED_TOOLS:
        sys.exit(0)

    command = tool_input.get("command", "")

    # 檢查遞迴強制刪除（涵蓋旗標順序與寫法變體）→ deny
    if is_recursive_force_delete(command):
        output_decision(
            "deny",
            f"⛔ 安全攔截：指令包含遞迴強制刪除。\n"
            f"被攔截的指令：{command}\n"
            f"請改用更安全的方式，或由使用者在終端機手動執行。"
        )
        sys.exit(0)

    # 檢查危險指令 → deny
    for pattern in DANGEROUS_PATTERNS:
        if pattern.lower() in command.lower():
            output_decision(
                "deny",
                f"⛔ 安全攔截：指令包含危險操作 '{pattern}'。\n"
                f"被攔截的指令：{command}\n"
                f"請改用更安全的方式，或由使用者在終端機手動執行。"
            )
            sys.exit(0)

    # 檢查可疑指令 → ask（警告但交給使用者放行）
    for pattern in ASK_PATTERNS:
        if pattern.lower() in command.lower():
            output_decision(
                "ask",
                f"⚠️ 注意：指令包含可能不可逆的操作 '{pattern}'。\n"
                f"指令：{command}\n"
                f"請確認這是你要做的事。"
            )
            sys.exit(0)

    # 安全的指令，讓它通過（exit 0 且不輸出 = 不干預）
    sys.exit(0)

if __name__ == "__main__":
    main()
