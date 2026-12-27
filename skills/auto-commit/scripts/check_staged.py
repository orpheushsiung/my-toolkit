#!/usr/bin/env python3
"""
分析 Git 暫存區的變動，輸出結構化資訊供 Claude 判斷 commit 類型。
"""
import subprocess
import json
import sys

def get_staged_files():
    """取得所有暫存中的檔案清單"""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-status"],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return {"error": "不在 Git 專案目錄，或沒有暫存的檔案"}

    files = []
    for line in result.stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("\t")
        status = parts[0]
        filename = parts[1] if len(parts) > 1 else ""
        files.append({"status": status, "file": filename})
    return files

def get_diff_summary():
    """取得暫存變動的差異摘要"""
    result = subprocess.run(
        ["git", "diff", "--cached", "--stat"],
        capture_output=True, text=True
    )
    return result.stdout.strip()

def classify_changes(files):
    """根據檔案類型初步判斷 commit 類型"""
    if not files or isinstance(files, dict):
        return "unknown"

    filenames = [f["file"] for f in files]
    statuses = [f["status"] for f in files]

    # 全是文件更新
    doc_extensions = {".md", ".txt", ".rst", ".adoc"}
    if all(any(f.endswith(ext) for ext in doc_extensions) for f in filenames):
        return "docs"

    # 有新增檔案且有 A (Added) 狀態
    if "A" in statuses:
        return "feat"

    # 只有 M (Modified)
    if all(s == "M" for s in statuses):
        return "fix_or_refactor"

    return "mixed"

def main():
    files = get_staged_files()
    diff_summary = get_diff_summary()
    change_type = classify_changes(files)

    output = {
        "staged_files": files,
        "diff_summary": diff_summary,
        "suggested_type": change_type,
        "file_count": len(files) if isinstance(files, list) else 0
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
