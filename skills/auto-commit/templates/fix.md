# Bug 修復 commit 訊息模板

格式：fix: [修了什麼問題]

規則：
- 說明修了「什麼問題」，不只是「改了什麼」
- 如果有對應的 Issue，在第三行加 Fixes #123
- 避免模糊描述（不要用 fix bug、fix issue）

範例：
fix: prevent ZeroDivisionError when divisor is zero
fix: return list copy in get_all_users to prevent mutation

Fixes #42
