---
name: auto-commit
description: 分析 Git 暫存區變動，自動生成符合 Conventional Commits 規範的提交訊息並在確認後執行 commit。當使用者說「幫我 commit」「生成 commit 訊息」「commit message」「提交程式碼」時使用。
---

# Auto Commit Skill

## 說明
分析目前 Git 暫存區（staged area）的變動，
根據變動類型自動生成符合 Conventional Commits 規範的 commit 訊息。

## 前置需求
- git
- Python 3（執行 scripts/check_staged.py）

## 執行流程

### 第一步：分析暫存區
執行 `scripts/check_staged.py`，取得暫存檔案清單和變動摘要。

如果暫存區是空的（file_count 為 0），告知使用者需要先 `git add`，停止執行。

### 第二步：判斷 commit 類型
根據 check_staged.py 的輸出和以下規則判斷類型：

| 情況 | 類型 | 模板 |
|------|------|------|
| 新增了新的函式或功能 | feat | templates/feat.md |
| 修復了 Bug | fix | templates/fix.md |
| 只更新了文件 | docs | templates/docs.md |
| 重整了程式碼結構但功能不變 | refactor | 無模板，自行生成 |
| 以上皆有 | 詢問使用者 | — |

### 第三步：生成 commit 訊息
根據判斷的類型，載入對應的模板（`templates/` 資料夾），
結合暫存區的實際變動，生成 commit 訊息。

生成的訊息必須：
- 第一行不超過 72 個字元
- 使用英文（國際慣例）
- 符合對應模板的格式

### 第四步：顯示並確認
以下列格式顯示生成的 commit 訊息：

```
建議的 commit 訊息：

  [類型前綴]: [訊息內容]

  [可選的詳細說明]

確認執行 `git commit -m "..."` 嗎？(y/n/edit)
```

- 使用者輸入 `y` → 執行 git commit
- 使用者輸入 `n` → 取消
- 使用者輸入 `edit` → 讓使用者手動修改後再確認

### 第五步：執行並回報
執行 git commit，顯示結果（commit hash 和訊息）。
