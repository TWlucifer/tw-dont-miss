# 別漏了（快訊網站）

重要但容易漏掉的台灣生活資訊，每則一兩句話講重點，附政府原始連結。每 2～3 天更新一期。
網站：https://tw-dont-miss.eddie25796.workers.dev（Cloudflare Workers 靜態網站，接 GitHub，push 後約 1 分鐘自動上線；設定在 wrangler.jsonc）
回覆一律用繁體中文、台灣用語，簡短。

## 檔案
- `posts/YYYY-MM-DD.json`：每期一個檔，檔名＝日期。格式看現有檔案
- `build.py`：`python build.py` 產生 `upload/`（首頁、每期頁、所有期數、RSS、sitemap）
- `upload/`：Cloudflare 的輸出資料夾（要 commit）
- `更新紀錄.md`：每期更新、錯誤、待辦

## 每期怎麼寫
1. 找近 2～3 天的新資訊，優先順序：
   - 申請截止、領獎、繳稅繳費期限（錯過會少拿錢或被罰）
   - 即將上路的新制（勞工、勞健保、稅、交通、補助）
   - 新的詐騙手法、商品召回、食安警示
   - 很多人不知道可以申請的補助、免費服務
2. 來源一定要是政府機關原文（gov.tw、law.moj.gov.tw、etax.nat.gov.tw 等）。只在新聞看到、查不到官方原文的，不要寫
3. 每期 4～8 則。每則：
   - `title`：一句話，盡量放日期或金額
   - `summary`：1～2 句，誰要注意、要做什麼；用自己的話寫，不要複製原文
   - `cat`：補助、勞工、勞保、長照、發票、稅務、健保、詐騙、交通、其他
   - `deadline`（截止日）、`effective`（上路日）、`start`（開始日）：有才填，格式 YYYY-MM-DD
   - `links`：1～3 個官方連結
4. 不重複之前寫過的（除非有新進度）；之前寫過但還沒到期的，首頁「快到期」會自動顯示
5. 不確定的寫「依某機關說明」或「以公告為準」，不要猜

## 上線
- `python build.py` → `git add -A` → `git commit` → `git push`，Cloudflare 會自動部署
- push 前先在本機看一次（launch.json 的 news 設定，port 8766）
- 上線後用 `notify-discord.ps1`（上一層資料夾）傳通知：期數標題＋網址

## 規則
- 金鑰、密碼不要寫進任何檔案、不要 commit
- 不要回覆或聯絡網站讀者，不要改帳號設定
- 不要放沒有官方來源的資訊；醫療、投資建議不要寫
