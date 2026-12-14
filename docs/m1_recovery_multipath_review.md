# M1 准入前置：多路徑封存恢復與原生驗證（2026-12-14）

## 決策及範圍
使用者同意在原六步正式准入順序前增加第零步。先復用可信封存、以同版固定雜湊核對，不依賴 Git DNS；再補全公開疊加檔案、接入新物理候選、重跑原門檻、補 E017/E018、獨立審核，最後才放行。基線 M34、原始登記表、main、runtime、LATEST 及根清單不變。
本次原生 git ls-remote 實際回傳 128：Could not resolve host: github.com。未修改 DNS、網路限制或伺服器地址。以使用者已保存於檔案庫的原封存 bytes 搬入執行環境；這一路徑已實際成功，但需要有權限的檔案庫轉接，並非 Python 工具可以直接操作 ChatGPT 檔案庫。

## 實作
- 固定完整44包可信計畫 validation/m1_recovery_archive_pins.json，Git blob 3d93cc7809f7d9cc19f92581b63eef768ac78dbc。核對實際外層 bytes、大小、SHA256、內部清單與各增量累積清單。計畫不新增檔案庫私有識別碼。
- tools/m1_recovery_multipath.py：先驗證本地快取，依序嘗試本地鏡像（包括檔案庫轉接後的原始 bytes）；可明確啟用 HTTPS 來源、有限重試與 socket timeout，預設離線。逐塊串流、只發布完整符合 pin 的檔案；不覆寫壞快取，錯誤結構化記錄。恢復至新目錄，驗證所有 payload 後才發布。可信、靜止輸入及同檔案系統的正常運行假設；非敵對或斷電/並行安全證明。網路 socket timeout 非整個下載的硬截止。
- 原 M236 驗證器初次執行遭後來封存欄位不相容拒絕，已先記錄於 amendment。新轉接處理實際歷史欄位及明確缺欄案例；每包的外部固定雜湊、數目和累積清單仍須全部吻合。保留原驗證器及原封存。測試源與原生執行版本 blob b84a99e43eabe30599931238396bace155358af6，實作 blob ba9ee4a81e502db55245e62fb0d53cb7dc48b905。

## 原生結果
44/44 封存（M34、M226、M227–267、M268 native addendum），總183558284 bytes。1178基底+3272補充=4450個 payload 全部驗證及實際還原。原始 v0.11 ZIP SHA256 吻合。累積補充清單 SHA256 0af6677343f5c7169886f90ddf307a8c44c85ddaf18ea1fc737d84606c4fe0ee。歷史測試後再查4450份 payload，變更0、額外檔案0。第一次 acquisition 183558284 bytes copied；第二次無鏡像/無網路，44 cache hits，新增複製0 bytes，仍重新讀取核對雜湊，未量測速度/RSS。9/9恢復工具測試通過（損壞鏡像切換、部分續接、快取衝突不覆寫、模擬中斷/有限重試及離線不觸發網路、非法計畫、內層/累積雜湊拒絕與新目錄恢復、未知缺欄拒絕）。22/22歷史基線與准入單元測試通過。真實 HTTPS 成功下載未驗證；重試與中斷以注入式測試驗證；非 HTTP Range byte-level 續傳或原生 Git 自動 clone。正式准入原生 CLI exit 2 BLOCKED：331 E / 13 PLAY NOT_RUN、44開放前置。
原始 native M1e-alpha5歷史同場景1/2/4兩個獨立 Python 進程重播，排除計時欄位後位元相同，原記錄精確吻合：泥沙65.736230969114/107.766397529105/127.874548313755kg；水/固殘差均0，差距縮小，原2→4相對差0.15724904642722426>0.1 FAIL。此為歷史求解器重播，不是新物理權威候選驗收。原始歷史基線測試要求保留失敗，故單元測試 PASS 不等於 M1 PASS。
實際結果 validation/m1_recovery_native_summary.json，blob 10a5b70c95ca41d23928175d478eba2265fef057。上述三份實作/測試/結果及計畫 GitHub 回讀 blob 皆與原生相符。

## 重現（Python 標準函式庫）
以可信固定 commit 取得工具、計畫及原 M236 helper；將44包原 bytes 從已核准來源放到 STAGING，CACHE 為專用目錄，NEW_ROOT 必須尚不存在。原生執行：
    python -m tools.m1_recovery_multipath validation/m1_recovery_archive_pins.json CACHE --mirror STAGING --destination NEW_ROOT
    python -m tools.m1_recovery_multipath validation/m1_recovery_archive_pins.json CACHE
    PYTHONPATH=tools:tests:. PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_m1_recovery_multipath
在 NEW_ROOT：
    PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 python -m unittest -v test_m0r_m1_baseline test_m3c_admission
    PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python -m tools.audit_admission --summary
最後一命令預期 exit2（未放行），不是程式故障。固定原始 baseline((1,2,4))，排除 seconds 比較兩次。
 
## 未完成及接續
原生執行環境可用，封存鏈完整還原；仍不是完整最新研究目錄：437bb4c2efdadc2354350fd504768de2b680a3e4 原20公開-only疊加及後續次網格研究/准入檔案未全部物化，需依各固定提交/manifest精確取回、校驗、只增補或明確版本對照，不能混寫權威內容。暫存原生目錄不能保證跨會話留存；原有檔案庫44包及GitHub計畫可重建。沒有上傳私有封存原件，沒有獨立主機、完整新研究原生複驗、新權威整合、E017碳/E018分時AMR、LC07完成或正式放行。下一步補齊公開疊加及其完整性核對，建立版本化相容權威候選，沿原六步推進；外部泥沙FAIL及Ritter FAIL不變。禁止為通過而調低門檻或把局部 PASS 登記為正式 PASS。
