## 2026-12-18｜I71 接續資格核對（非新物理版本）
BBBB BACKUP_INDEX.json blob e9899a887cc99719802c763143321b7378644773 已記錄 I70 VERIFIED_RESTORE，2026-12-17T17:51:05.987Z，原 I65 串行中480/細280共760收據通過、庫存殘差0、DB SHA不變。此為讀回 Dots 證據，非 GPT 新重播。取代下方歷史 IN_PROGRESS 狀態；粗1000/中480/細280ms不變。下一步使用合適長運算環境重用 I65/I67 接續中520/細720ms至原1s；不得拼接 I71 新genesis。原一秒收斂 NOT_RUN、M1 NOT_ADMITTED，I63–65停滯紀錄保留。此次僅交接核對，不計實質工程輪、不新增大型資產、不重傳、不改main。統一政策仍有效。

## 2026-12-18｜I71 最新恢復指標
最新實際工程 dev/m1-i71 commit a44dda04f5898121a8091960c66c60ebf43339ed，請讀其 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md。I70兩DB私人精確恢復PASS，原760筆串行完整重播在最新索引仍IN_PROGRESS；主候選粗1000/中480/細280ms不變。I71另行新genesis有限指定海平面庫存接口，42步原核心收據一致、精確全域水泥沙碳守恆及8拒絕+1正控制通過；未解決動態連通與耗盡水位，不接到I70歷史，不正式准入。無新大型資產。詳見 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dev/m1-i71/docs/m1_integration_i71_review.md 。先核對Dots資格再用既有長運行入口接續中細原1s，不強推不回退。

## 2026-12-18｜I70 最新恢復指標
最新實際工程 dev/m1-i70 commit 6eae9500bb1097e9d4c7487b0bedb77e16589ba3，請讀其 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md。I68 Dots VERIFIED_RESTORE（原I65全1736收據PASS）；I70新24事件、粗1000ms/中480ms/細280ms，全部新事件原模型收據PASS、兩庫精確增量恢復，完整新庫獨立重播尚未完成，M1 NOT_ADMITTED。I70私人封存待轉交，不重傳I68。詳見 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dev/m1-i70/docs/m1_integration_i70_review.md 。保留歷史，不強推或回退。

## 2026-12-18｜I69 最新恢復指標（完整程式與證據在開發分支）
本輪最新實際工程為 dev/m1-i69 commit 46295feaad5957de28a3c9be6eb2653ccc7ed7e0。請先讀該分支 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md；原 handoff 歷史保留。I68 粗1000ms、中464ms、細272ms 不變；I69 中網格464/464全事件平行原模型重播及守恆收據PASS、殘差0，並非 Dots 原串行重播通過或新增演化。I68私人遠端及三DB恢復PASS，Dots原串行完整重播索引仍IN_PROGRESS，不重傳。M1 NOT_ADMITTED。完整報告：https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dev/m1-i69/docs/m1_integration_i69_review.md 。先核對 BBBB 索引，勿回退重做 I68，勿強制推送。

## 2026-12-17｜I68 恢復指標（handoff ref 更新被拒，完整開發分支已保存）
本輪最新實際工程為 dev/m1-i68 commit c1500914a4141240494823397bfc9a117f0b54da。請先讀該分支 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md；原 handoff 其餘歷史內容保留。粗1000ms、中464ms、細272ms，新936事件，原模型首末六筆抽驗PASS、三庫結構與增量恢復精確；完整原版重播尚未完成，M1 NOT_ADMITTED。私人 I68 封存 PENDING_TRANSFER，請先核對 BBBB BACKUP_INDEX.json 與 Dots 結果，勿回退重做 I67。完整報告： https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dev/m1-i68/docs/m1_integration_i68_review.md 。不 force push 或覆蓋歷史。

## 2026-12-18｜M1-I71：有限海域庫存接口接入既有共同核心候選（非正式准入）
父I70 6eae9500bb1097e9d4c7487b0bedb77e16589ba3。讀回handoff及I70三文件、政策、BBBB索引與I70 Release兩附件metadata、原v0.11 Release metadata。I70 Dots索引7e279aa20942a4eb998e393175c6b0b35bb0465b記錄VERIFIED_REMOTE_BYTES、兩DB精確恢復，原760筆串行重播仍IN_PROGRESS（2026-12-17T17:19:45.731Z）；不重傳、不提前放行I70接續。GPT本地I33/I62/I65/I66/I68/I70六封存552個payload SHA/CRC/精確成員集合通過，原v0.11封存SHA/CRC通過，既有粗I68、中細I70 DB SHA通過；非新遠端binary或新完整物理重播。利用等待資格的間隔處理另一正式障礙：有限海域庫存。I71 finite_reservoir.py於獨立新genesis包覆原I65模型與原收據，從每格surface+pore net reset重新核對海域水支付/回收、泥沙、碳累計出口，外部有限清水庫與固體/碳接收庫均為精確有理數/整數庫存，期初支付不足拒絕整個原子事件，不借用同一步回收。未修改原核心、未拼接歷史。原I68三解析度只讀回歸40/1/1步，42/42重新計算的核心狀態與收據逐字一致、原收據稽核、區域加外部海域水/泥沙/碳精確守恆。粗40ms累計固體3286703148ng、碳230069219ng全部進外庫；實際中網格第1步正供水且同一步有大量回流，0期初水庫拒絕、DB byte不變；精確期初供水接受，Ledger commit/reopen/原版全事件重播通過；8拒絕+1正向控制PASS。42步是必要邊界接口回歸非一秒驗收或新權威歷史；無真海洋混合/回流泥沙、耗盡後水位調整或動態連通拓撲，僅固定指定海平面下的有限清水預算與物質接收帳本，未正式整合。9.629s整套測試非受控加速；全球速度未知。I70安全點粗1000/中480/細280ms維持，原一秒三解析度10%與嚴格縮小NOT_RUN，E017/E018/M0/LC07/M1未准入。I63–65停滯紀錄保留，不重置、不重複短窗泥沙研究；長運算限制未解除，I70資格通過後優先採原I67 resume_opt.py及I65 resume_uniform.py在合適長運算環境直接完成兩個原始1s，保留既有完整驗證與父前綴，避免反覆小批交接。有限庫存另候選待實際動態海岸/耗盡物理解法；真AMR等仍待。無新唯一大型資產，無重複Dots封存。30/25/20/10/10/5與原標準不變，不改main、不刪、不付費，提示詞VALID。

## 2026-12-18｜M1-I70：I68原版獨立環境資格通過，新增24個共同核心事件（非正式准入）
父I69 46295feaad5957de28a3c9be6eb2653ccc7ed7e0。核對handoff及I69三文件、政策、BBBB索引與I68 Release八附件metadata；Dots索引64aee9c9685ce99d0f241f2b393b52689996c387記錄I68 VERIFIED_RESTORE、原I65無I67原版完整1736/1736收據、殘差0、退出0、三庫SHA不變，總wall1082.077s；同求解器獨立環境，非獨立物理求解器。GPT本地I33/I62/I65/I66/I68共526 payload及v0.11 170 SHA/CRC重新核對、I68三DB釘選一致，非本輪私人遠端binary下載。I70 opt-in只接受已獲Dots資格的精確I68中/細父庫，先copy/完整結構hash鏈/genesis/clock/SQLite核對，再以外部資格為信任輸入設定既有I61 process-local cache，重用I65/I63/I67不改物理/帳本；非通用免重播方案，不取代原版新DB完整重播。四個拒絕控制PASS。兩程序原target1e9 ns，中464→480ms新增16（兩8步批），細272→280ms新增8（兩4步批）；粗1000ms不變。原工具提交後逾時中斷串行後綴驗證、無runner result JSON，分別以I69原模型worker全部24新事件逐步重演/原收據稽核PASS，再核對全部段界與父庫累計出口/前綴；首次suffix聚合變數拼寫錯誤已修正後通過，兩庫零新事件庫存殘差、CFL最大.06488722696206492/.12930590777143716，全部1ms，SQLite integrity/FK PASS。原prefix核對7.040/9.225s，新增批提交12.822/10.792s（並行負載，非受控加速）；原世界速度未知。新I70完整760筆原串行獨立重播未做，M1一秒三解析度10%及嚴格縮小NOT_RUN，E017/E018/M0/LC07/M1未准入。I63–65停滯紀錄不重置，停止重複短窗物理研究；仍受長運算環境限制。增量5267713B、不分卷、26 payload/27成員，SHA/CRC、最終ZIP提取後兩庫精確恢復PASS；I68已VERIFIED_RESTORE不重傳，I70 PENDING_TRANSFER至Dots。下一步I70私人備份及480+280完整原版重播，接續剩餘中520/細720ms至原1s，採用可持續長執行環境而非反覆小批；動態海岸/有限庫存/AMR等仍待。30/25/20/10/10/5與原標準不變，不改main、不刪、不付費，提示詞VALID。詳見 docs/m1_integration_i70_review.md。

## 2026-12-18｜M1-I69：I68 中網格全歷史平行原模型重播通過（非正式准入）
恢復 I68 c1500914a4141240494823397bfc9a117f0b54da，讀回 handoff 三文件及其 I68 指標、I68 三文件、政策、BBBB 索引/Release。Dots 已記錄 I68 VERIFIED_REMOTE_BYTES、8附件遠端核對、三DB精確恢復，原版完整重播仍 IN_PROGRESS（2026-12-17T16:21:25.728Z），不重傳，不冒稱 Dots 全重播。GPT 本地 I33/I62/I65/I66/I68 526 payload、v0.11 170 SHA/CRC、I68七卷重組126255081B及原SHA通過；三個現有DB bytes/SHA不變，非本輪私人遠端binary下載或新DB恢復。新 parallel_replay.py 使用原 I65 model_for、Ledger.next、choose及原 I58收據 audit，SQLite唯讀 immutable、釘選DB、四個獨立程序分段全覆蓋，每事件實際重演、canonical/hash、起源、段界、逐步守恆與累計出口；不修改模型或資料庫，不取代原串行驗收或獨立求解器，假定信任環境、固定檔案無並行寫入。10個拒絕控制PASS（含重新雜湊的假物理事件）。歷史 I65粗112步全重演/收據/既有science欄位完全一致，6.592s；原歷史19.746s非本輪控制比較，不宣稱加速倍率。I68 中網格464/464全事件重演及收據PASS、分段邊界精確、庫存殘差0、最大CFL0.06479088237795673、泥沙853325927047455ng、碳31743293022994ng，DB SHA d1c35a7575e29fb710059326fba07e329a1259fbf4dffd86265270ea1395b46d 不變，wall239.111s，四段42.581/89.668/161.515/238.408s，退出0。後期事件資料量大，四等事件段明顯不均；byte-balanced僅觀察提案，未採用。無新演化事件、無新唯一大型資產、無新私人封存；安全點仍I68粗1000/中464/細272ms。原一秒三解析度10%及嚴格縮小未執行、M1 NOT_ADMITTED；I63–65停滯紀錄保留，不重置。下一輪先核對Dots原串行完整重播，資格通過後只接續中細至原1秒，不重做粗，不再重複短窗研究；動態海岸有限海域、真AMR/reflux、E/M0/LC07仍待。統一政策與30/25/20/10/10/5不變；全球速度未實測。提示詞VALID。不改main、不刪、不付費。詳見 docs/m1_integration_i69_review.md。

## 2026-12-17｜M1-I68 三解析度實際接續：粗網格達原始1秒（未正式准入）
父 I67 aa18ba7947071f6bd9bce3ac575b222dc623e24d。統一政策及30/25/20/10/10/5維持。I66私人VERIFIED_RESTORE（576原模型收據）；本地I33/I62/I65/I66 501 payload及v0.11 170 SHA/CRC重核。重用I65/I63/I58/I61及I67 opt-in精確聚合，三程序各自新DB、原target 1e9 ns、32步原子批次、無係數/模型/歷史拼接變更。粗576→1000ms +424事件14批，原target到達；中112→464ms +352事件11批、細112→272ms +160事件5批，安全邊界主動停止；合計936新事件。三庫1739列（含genesis）鏈/前綴/時鐘/CFL/累計出口/integrity/FK一致，CFL最大0.0325343/0.0647909/0.1290358，全部1ms。粗1s出口2638658845511373ng，對歷史I45 2638658845511770ng差397ng，非借用歷史答案。原未優化模型各新歷史首末2事件（577/1000、113/464、113/272）狀態收據逐字相等及原收據稽核PASS。三個原版完整驗證程序已啟動但受本輪時間限制，在已提交、無journal的DB上主動終止，exit143，無完整result；不得聲稱全歷史物理重播/零庫存殘差全程通過。重新核對三DB SHA不變。提交時間349.477/224.360/252.734s含首次前綴重播及並行負載，非受控全引擎加速。三庫不同時刻，不執行或冒稱10%及嚴格縮小門檻；E017/E018/M0/LC07/M1 NOT_ADMITTED。I63–65停滯紀錄不重置，I68已有新共同演化歷史但尚待完整資格驗證。重用I33 page delta保存三庫（I66/I65父），25 payload、26 ZIP成員、7卷，每卷<20MB、重組SHA/CRC/內部SHA及最終ZIP解出後三庫精確恢復通過；PENDING_TRANSFER至Dots，非新物理重播。下一步先Dots遠端下載與全原版重播1000/464/272收據；資格通過後中細繼續原始1秒，不重做粗歷史；長執行環境不足即轉移既有求解器，不再重複短窗研究。動態海岸有限海域、真AMR/reflux、E/M0/LC07仍待。無main、刪除、付費或正式放行。提示詞VALID。詳見 docs/m1_integration_i68_review.md 及 integration/i68/public_summary.json。

## 2026-12-17｜M1-I67 精確床層聚合補丁（非正式准入）
I66 私人索引與指定 Release 兩附件 metadata 一致，Dots 已 VERIFIED_RESTORE、576/576 原模型重播；GPT 重新取得 Library I33/I62/I65/I66，501 payload SHA/CRC/精確成員及原 v0.11 170 SHA/CRC 通過，恢復粗576ms DB byte/結構精確。非 GPT 遠端 binary 或新完整 I66 物理重播。剖析第576步，262 geometry calls 累計0.990s，三次validate累計1.129s（重疊不相加）。重用原Fraction及 I65/I63/I58/I61；新增依孔隙率、分母整數分類聚合 opt-in，無物理/帳本格式變更；1000合成精確測試、三回退/復原控制及五歷史事件三解析度 state/receipt byte一致，兩次5組同一576步耗時中位比0.476768/0.467692、5/5較快，各含CFL+model不含DB/全重播。新resume_opt.py 單程序批次接入，112→128ms已知I65歷史16事件提交成功，129列及DB SHA完全一致，integrity/FK PASS；原驗證程序逾時未寫結果JSON，故新完整物理重播 NOT_RUN/不算通過，非新唯一歷史或新正式窗口。原一秒仍 NOT_RUN，安全點粗576/中112/細112；I63–65原根本障礙不重置，I67為實測效能障礙局部補丁，非泥沙正式指標改善。優先原一秒接續及原版重播，必要較長運算環境；動態海岸有限海域、真AMR、E/M0/LC07仍待。無新唯一大資產，不重傳。保留政策、30/25/20/10/10/5，不改main、不刪、不付費。提示詞VALID。詳見 docs/m1_integration_i67_review.md。

## 2026-12-17｜M1-I66 完成回報（非正式准入）
統一指引 docs/UNIFIED_ENGINE_POLICY.md 已生效（可執行摘要、保留原政策）；I63–65三輪同一泥沙正式指標未改善，停止相似短窗物理改寫，根本障礙不重置。I65私人已VERIFIED_RESTORE。重新恢復I33→I36完整516成員及I45證書，306命令/3000微步歷史收據及6零時刻命令重演核對；非新I45物理重播。I45歷史112ms與I65三出口只差4/4/14ng，歷史112ms相對差68.147255%而1s為6.044779%且嚴格縮小，故短窗不證明侵蝕律錯誤。
I65同原物理從已核實粗128ms副本延續，目標1s，7批64步，安全邊界主動停止576ms（不是物理拒絕）；新增448事件，129父列逐字保留；原Ledger完整576步重播、576收據稽核、精確零庫存殘差、CFL最大0.03201874672916135、全1ms。出口764499988686235ng對I45相同576ms 764499988686331ng差96ng。提交235.260s、完整重播190.061s、含重播全部驗證318.468s；非受控加速，後期成本增長。中/細仍112ms。DB 85745664B SHA 33be7a90991e23acfd733c12da60508c39269610335c503cb858378606295271。重用I33 page delta，封存17835199B、不分卷、10 payload、CRC/SHA、兩次恢復副本精確位元組/結構/前綴通過，副本全物理重播待Dots。I65/I62/I33依賴，I45/I36僅歷史比較。原一秒10%/嚴格縮小正式測試仍未執行、E017/E018/M0/M1 NOT_ADMITTED。保留原門檻、歷史及物理係數；不改main、不刪、不付費。下一輪既有候選接續完整一秒，僅真效能瓶頸優化；動態海岸有限庫存、AMR、M0/LC07待。提示詞VALID。

## 2026-12-17｜M1-I66 防停滯審查與歷史一秒證據恢復（工程中間交接，非正式准入）
使用者批准統一指引 docs/UNIFIED_ENGINE_POLICY.md；採用30/25/20/10/10/5。I63–I65三輪泥沙正式指標未改善（CFL、均勻入口、恢復有工程進展），根本障礙仍開放；停止相似短窗口調係數/新候選路線。I65 Dots VERIFIED_RESTORE、I62/I63既有已驗證。GPT從Library重新取得I34/35/36增量、I45證據並以I33重建I36，469/491/516成員、I36 manifest及三DB精確SHA；重新核對I45證書及306命令、3000歷史微步時間/鏈/outbox/出口（唯讀收據審查，非重新物理演化）。六零時刻海平面命令實際重演一致。I45 112ms出口1984865096468/7505153480535/23562030292234ng，I65 1984865096464/7505153480539/23562030292220ng，絕對差4/4/14ng；I45當時亦68.147255%，1s才6.044779%且嚴格縮小。故不得將112ms當正式失敗或以此修改原物理。I45作歷史參考，I65共同核心保留並朝原1s接續，不拼接歷史。I36本輪重新恢復成功，原DB未變。粗網格新副本正在本輪受控運行/核對；此交接不聲稱新候選完整重播或1s結果，待本輪後續實際紀錄。E017/E018/M0/M1 NOT_ADMITTED；動態海岸有限庫存、真AMR及前置驗收仍待。

## 2026-12-17｜M1-I65：原生均勻112ms實際演化與可恢復接續（非正式准入）
父I64 ea2d1b7788ddc4130b79893d5e7fb44e992970c2。I62/I63私人VERIFIED_RESTORE保留。中斷前本地已完成三個I60原生零時刻開始的新I64 uniform route候選，I63自適應調度、I58物理、I61帳本；25/100/400格各112ms、112筆完整原Ledger重播及收據稽核，均1ms、CFL最大.03073449/.06158416/.12331198，庫存殘差精確零。粗網格在新副本112→128ms新增16事件，原113含genesis列逐字保留，128筆完整重播/稽核通過。四程序exit0。本輪中斷恢復重新核對四結果JSON與log、468含genesis列的SHA/鏈/時鐘/CFL/末事件、DB SHA/integrity/FK與原前綴；非新物理重播。重新核對v0.11/I33/I62/I63外SHA一致，未新I36恢復或私人二進位遠端下載。
112ms均勻出口1.984865096464/7.505153480539/23.562030292220kg，粗中差5.520288384075、中細16.056876811681kg，相對68.147255%、嚴格縮小FAIL；混合I63 44.315468%保留。兩種支撐的比較不是控制所有因素的因果試驗（細網格時間步及幾何也不同），不降低原始一秒/10%門檻。均勻侵蝕15.8043/39.6969/77.6347kg，剪應力/輸運解析度敏感仍待修正；不任意調係數、不拼接歷史。無受控加速或全球速度證據。四資料庫、結果與重播log、程式及README封存21772347B，23 payload，2卷，重組/CRC/內部SHA/解壓恢復副本結構核對通過；恢復副本完整重播待Dots，PENDING_TRANSFER，重用已驗證I62/I33（I63僅比較及調度程式來源，調度程式已內附）。E017/E018/M0/M1 NOT_ADMITTED。下一步次網格剪應力與共同面輸運的實際修正，保留候選及一秒可接續入口；動態海岸/有限庫存/真AMR/LC07仍待。新版權重25/20/20/15/15/5，提示詞VALID；不改main、不刪、不付費。

## 2026-12-17｜M1-I64：跨解析度收據分解、均勻網格入口與I63恢復驗證修正（非正式准入）
父I63 444f3a19a3e199478892e8e136e96138577b4f8c。遠端私人I62、I63均VERIFIED_RESTORE，I63遠端兩附件大小/SHA與索引相符，Dots恢復精確147288064B、125/125收據重播、零庫存殘差；其原驗證wrapper因JSON數字鍵排序與字串鍵排序不同先失敗，Dots只修本地比較後成功，非物理失敗。GPT本輪重核I33/I62/I63封存438+30+13內部payload、CRC及外SHA，v0.11外SHA/CRC；未新做I36恢復、私人binary遠端下載或I63完整物理重播。新verify_fields.py只對new_dt_counts正規化合法整數鍵及正計數，拒絕重複別名、非法型別/範圍、真計數差及其他雜湊差；9負控制PASS，verify_restored_v2保留原verify函數和所有其他欄位比較，未另跑完整新版wrapper。
三個釘選資料庫共992含genesis資料列逐筆canonical/hash/鏈/時鐘核對；六共同時間1/16/32/64/96/112ms的出口=跨海陸T淨額及懸浮量=E-D-dry-export均精確通過；不是新物理重播。112ms E=47.781199112745/80.421302614054/118.756410971326kg、export=13.350140401239/32.714488558104/58.749687930166kg、land→sea water=3.4004258223610737/3.294900590598861/3.166639269077663m³。初始表水46m³、海面3m²、界長4m相同；岸鄰陸地格面積2.5/1.25/.625m²非相同物理帶；碳初值仍752/790/798.5kg差異。水量接近而侵蝕/懸浮輸運強解析度敏感，非因果隔離；112ms 44.315468%及差距擴大仍FAIL。
重用I33既有E018 uniform_bed_diagnostic，prepare_uniform.py釘選I58原blob、僅替換新候選MODEL與均勻/混合入口dispatch，生成SHA 5947fead200b121438d23db6c31b0f7c191b1f937573c7c45f5b8e494f1d9586；不改祖先，獨立context，均勻25/100/400格從I60零時刻各3ms、原Ledger重播及9筆收據PASS、CFL<=.4、出口均0；三混合配置各一步與I58收據完全相同（state除MODEL/context相同），原I58均勻拒絕3/3重現。僅接口回歸非收斂驗收，未建立完整一秒運行入口/新版自適應重播驗收；不得拼接歷史。G1既有flat storage/invert/aperture exact測試通過；未整合非平床G1/M268，原fixture無共同角點/strip資訊不得憑空生成，下一步用相同原生均勻支撐長窗及既有M268截面、原生侵蝕剪應力與共同通量定位修正，仍需正式一秒、動態海岸有限海域、真AMR/reflux、M0/LC07。無受控加速或全球速度，E017/E018/M0/M1 NOT_ADMITTED；無新唯一大型資產，全部小測試可重建，不重傳I63。新權重25/20/20/15/15/5，提示詞VALID；不改main、不刪、不付費。

## 2026-12-17｜M1-I63：CFL 自適應接續與共同112ms出口診斷（非正式准入）
父I62 0052155f32d86e8284af1a5ca260a73177ffc95c；遠端私人I62仍PENDING_TRANSFER、最新已完成I59備份保留。從本地封存恢復I62/I33，30+438 payload SHA/CRC一致，v0.11/I46/I59外SHA/CRC一致；非新I36世界恢復、非私人遠端下載。重用I62 rate_for與既有CFL拒絕原則、I58原物理及I61 session ledger；只在候選dt超0.4時減半，整數ns、1ms同步邊界、原solver守門保持，其他錯誤整批rollback。3合成測試PASS（含非CFL錯誤回滾、過期、外部篡改、非法rate/min ns、原Ledger重播）。細網格512格I62原庫副本96→112ms，97筆含genesis舊row逐字一致；29新事件=3×1ms+26×0.5ms，兩批16/13步，最大CFL .3999883827191198；新歷史125事件原Ledger完整重播與125收據、步長重新計算、出口及物質庫存精確稽核PASS。首次批次含96步opening replay，150.824s成功提交、150.267s完整重播、250.456s含稽核；非受控加速。短窗99→100ms兩個0.5ms對四個0.25ms泥沙出口1.140318578939/1.142443701056kg、差0.186015%，非長時誤差界。共同112ms從I62已驗證f1/f2歷史及I63新f4取13.350140401239/32.714488558104/58.749687930166kg，差距19.364348156865→26.035199372062kg，mid-fine相對44.315468%，嚴格縮小FAIL，非原始一秒門檻。明確保留失敗、靜態混合支撐與固定海岸限域；E017/E018/M0/M1 NOT_ADMITTED。
保存精確29事件delta，I62 f4副本重建147288064B SHA 24a8981c50c5f8965248773396af752ea58072a1d8c91deb1efd856b1c7894c4；截斷delta拒絕且無公開不完整目的檔，ZIP解壓後再恢復exact。新封存M1_I63_fine_adaptive_DELTA.zip 9646658B SHA 0d41742cc206097323880f5dd7b54ac63c95da20e9f4a8cde2f9a0f287f74c98，13 payload CRC/SHA通過，不分卷；依賴I62與I33，Dots待交付及恢復副本獨立完整重播。先確保I62私人備份，不重傳已核實附件。下一步優先既有次網格/通量/原生地形支撐差異診斷及實際整合，保留候選；一般多段自適應重播接口仍需擴展（本輪verify釘選原96ms固定前綴和112ms目標）。原一秒門檻不變，動態海岸/有限庫存、真AMR、M0/LC07待。新版權重25/20/20/15/15/5，提示詞VALID；不修改main、不刪、不付費。

## 2026-12-17｜M1-I62（共同海岸實際整合；未正式准入）
- I60 三個原生零時刻來源 + 未改 I58 物理 + I61 session ledger；同一 1m² 實體區域細化，32/128/512 格；均勻 mask 遭既有 mixed solver 拒絕，保留此障礙，不把混合診斷當原始均勻驗收。
- 原始 1ms 固定步長，16步原子批次。粗/中主動在安全批次邊界停於 544/320ms；細於 96ms 後批次拒絕回滾。三庫原 Ledger 完整重播與逐步稽核 960/960，庫存守恆精確零，資料庫 SHA 不變。
- 細網格唯讀定位 99→100ms CFL 0.400238087 > 0.4；0.5ms 試步 CFL 0.2001190435 且原收據稽核通過，未提交。下輪重用既有自適應 CFL 與精確 ns 帳本、獨立重播及時間誤差驗證；不拼接不同求解器歷史。
- 三時窗不相同，未做正式 10% 或嚴格差距縮小驗收；E017/E018/M0/M1 NOT_ADMITTED。固定海岸與靜態混合支撐仍不是動態有限海域或真 AMR/Refluxing。
- 86,444,509 bytes 候選封存，5 分卷，CRC、30 payload SHA、重組及恢復副本 DB 結構/雜湊/末頭通過；完整物理重播在原庫上做，恢復副本尚待 Dots 獨立重播。私人轉移 PENDING_TRANSFER，依賴已保存 I33。詳見 docs/m1_integration_i62_review.md 與 integration/i62/result.json。
- 新版補充政策仍有效；不改正式門檻、既有世界或 main，不付費、不刪資料。

# Dynamic Earth Engine — 開發接續入口

## 2026-12-17｜M1-I61 程序內已驗證前綴與效能政策（非正式准入）
父I60 9807a92a9754bb1e40b0d99b954aa01dbc76d071。使用者確認高效能共同核心補充指引 docs/HIGH_PERFORMANCE_CORE_POLICY.md，浮動25/20/20/15/15/5，正式門檻不變。實際重核保留Library來源v0.11外SHA/CRC、I33/I46/I59外SHA/CRC/438+15+9內部hash及380凍結來源、I59 batch程式；非fresh I36全世界恢復、GPT遠端binary下載NOT_RUN；私人索引I59 Dots VERIFIED_RESTORE、I60無新唯一資產及Release metadata一致。新增SessionLedger繼承I59 BatchLedger，首次完整物理重播，後續BEGIN IMMEDIATE內逐行原始body SHA256與程序內已驗證pin序列核對；提交後才保存新pin及head、拒絕回滾並失效；未建立跨程序可信checkpoint。可信確定性模型及程序記憶體、正常SQLite schema、SHA256抗碰撞假設；不聲稱抵抗任意schema/程序篡改。保留原Ledger完整重播、原canonical事件及收據。4 tests PASS 1.995s；合成四批5步50→20模型呼叫，重開完整21次；7拒絕情形含外部body/hash/刪/加/一致重算篡改、stale、中途故障；真實exit81/82恢復2/5事件。實際凍結R02固定床混合15格6ms水/固體exact且非靜止，原Ledger重新開啟無geometry cache完整重播，所有事件exact。五組同機交替、15格20×1ms、4批5步，包含批次提交不含結束後完整重播，候選/原版耗時比中位.5690895359266268、5/5較快，DB均3780608B、20事件+genesis逐列相同，結束每次完整重播PASS；不是I58海岸或全球加速，仍O(歷史bytes)掃描、無持久快取、無記憶體/長時擴展證明。E017/E018/M0/M1 NOT_ADMITTED，未執行I58三解析度新共同演化或一秒，I45/I59/I60保留；下一步將補丁作opt-in接I58真實共同起點，在相同支撐上驗證完整一秒、逐步收據、原始門檻及實測效能，並動態海岸、AMR、M0/LC07。無新唯一大型資產，提示詞VALID，不改main、不刪、不付費。

## 2026-12-17｜M1-I60 三解析度共同原生零時刻與精確出口驗收接口（非正式准入）
I59 handoff a993e81d03344836b08d25aa2325142a2f16e9f7。報告 docs/m1_integration_i60_review.md。實際從 Library 恢復原v0.11、I33兩卷、I46、I59，外SHA/CRC及170/438/15/9內部payload SHA通過；I59兩DB唯讀結構鏈各101筆、SHA/integrity/FK不變，GPT本輪未做I59完整物理重播或私人遠端二進位下載。Dots已記錄I59 VERIFIED_RESTORE，遠端附件metadata一致，獨立完整重播200/200收據、68.964s，非獨立物理解；不重傳。I46來源f1/f2最後原生時間50/30ms，因此I59相對100ms歷史不能直接當正式跨解析度比較。新增integration/i60/common_start.py重用凍結I33原生genesis及I46原始碳帳模型，三解析度從0獨立執行5000→0mm海平面命令，25/100/400原生格、3/12/48海格、各20000kg固體，初始出口與雨餘數0。兩次三DB完整零時刻事件重播與結果逐字一致，f1/f2事件2與原I46歷史prefix/head/state exact；f4不借用細格演化資料。既有目的地拒絕。舊I46依格序的碳tag在不同解析度不具有共同空間分布，非跨解析度碳驗收。新增export_screen.py復用原solid_out_ng的精確式：fine>0、|fine-mid|<|mid-coarse|、10|fine-mid|<=fine，必須三者共同一秒，7合成正負控制PASS；呼叫者仍須獨立核對來源與物理重播，非正式放行。未整合I58混合支撐或運行新一秒，無新效能測速；I59保存歷史，不拼接。下一步釘選I58完整依賴、以三共同零時刻初始化同物理，先確定相同物理空間mask或原始均勻支撐，連續一秒、獨立收據重播及原始出口門檻；動態海岸/有限海域、濕異質AMR、M0/LC07仍待。E017/E018/M0/M1 NOT_ADMITTED，I45及歷史FAIL保留。新DB可由已保存來源完全重建，無新唯一大型資產，不交Dots重複備份。提示詞VALID，不改main、不刪、不付費。

## 2026-12-17｜M1-I59 原子批次帳本與兩解析度100ms持久演化（非正式准入）
報告 docs/m1_integration_i59_review.md。I58 handoff cf26428d083989e5eccf989b9c3d746e8fe50fe9。核對原v0.11 170 SHA/CRC、I33 438 payload及380 positive來源、I46 15 payload、兩來源DB SHA/integrity/FK、I55–I58 Python程式雜湊；重用stage51，非fresh I36全世界恢復。Dots I46 VERIFIED_RESTORE、I45既有獨立證據及原v0.11遠端metadata核對；GPT遠端binary下載NOT_RUN。
不改I58物理，新增BatchLedger繼承原Ledger，BEGIN IMMEDIATE內完整opening replay一次，再執行1–128個原格式advance事件，逐步opening hash、每筆原canonical hash及收據保存，任一步拒絕則整批rollback；未啟用可信checkpoint跳過歷史。3個合成測試PASS 4.551s，10步原逐筆55次model calls對批次10次，逐筆內容與hash完全相同，8個拒絕含中途故障、過期、篡改、非法參數；子程序實際exit81/82提交前後恢復0/3事件。初次fork測試也PASS但有DeprecationWarning，改用subprocess重測。非物理海岸斷電驗收，非全引擎加速比例。
兩I46 snapshot獨立genesis，沿原I58連續30+70筆1ms批次，f1/f2 39/114格，各100ms持久歷史。兩原Ledger重新開啟完整重播100/100，另逐步獨立物質/動量/碳/餘數收據核對合計200筆，庫存殘差exact 0、取消subunits 0；3ms event hash與I58原持久歷史exact，30ms state pin與I58原direct歷史exact，無拼接。f1/f2最大分母160/197 bits，state max68563/123840 B，receipt max74236/206422 B，DB 11554816/26419200 B；批次提交11.2028+35.0980s/14.0476+86.6708s，原完整重播68.4393/70.0175s，並行環境非受控測速。100ms累計gross E66.870148/72.926416kg、B.334624/.574626kg，非原始跨解析度驗收。前10ms I57獨立於候選的精確對照歷史head exact；碳單格床/懸沙及累計出口最大abs差2/2/1及3/1/1ng，床/懸沙L1最大4/4及4/5ng。不是長期碳誤差保證。
新私人候選封存 M1_I59_100ms_CANDIDATE.zip 8318938 B SHA256 b82c8d152b95aaf64ef54aae715399a1ea1dda482e223455464bfbb491b3093b，9 payload，內manifest SHA256 cca6a08e0c394773736c5b684730698962677aa0b6888818c3ae39a022ab3e07，不需分卷。解壓後全部SHA/CRC/成員集合、兩DB完整性/FK/101筆含genesis及末head exact。完整物理重播在同bytes原DB完成，恢復副本只做bytes/schema/head，Dots待傳/遠端回讀/獨立重播（PENDING_TRANSFER）。I59候選不是I36世界增量，不覆蓋原世界。新archive不放公開庫。
無f4、新一秒、完整長期誤差預算、動量餘數回饋、動態海岸/有限海域、真AMR/reflux、獨立環境或M0/LC07新驗收。E017/E018/M0/M1 NOT_ADMITTED，保留I45 6.044779%/306及歷史FAIL。下一步使用同I58物理及I59持久候選，優先f4來源與原始收斂規格、延長至一秒、重播與存檔成本，並推進動態海域/有限庫存、濕異質AMR及M0/LC07；不降低門檻。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I58 有限精度泥沙支付與餘數回饋、30ms實際連續演化（非正式准入）
報告 docs/m1_integration_i58_review.md。I57 handoff adc69255865a190fff22c1ae9b64ad5a89d8107e。本輪核對原v0.11 170 SHA/CRC、I33 438 payload SHA/CRC與380 positive來源、I46 15 payload SHA/CRC及兩來源DB原SHA/integrity/FK；I57五程式git blob exact。保留stage51，非fresh I36完整DB恢復；Dots I46 VERIFIED_RESTORE、I45獨立證據及原v0.11遠端metadata一致，GPT遠端binary下載NOT_RUN。
重用凍結mixed_quantum_feedback_candidate.integer_proposals、I56比例開口供體及I57共同海岸物理、I48碳帳。新增bounded.py：E/B/D/T實際支付整數ng，固定2^32 subunits/ng的方向/供體綁定餘數，需求次單位向下量化，原開口庫存不截斷；受限供體fallback floor_cap並明記取消餘數、停用方向取消；無同微步入流信用。每筆支付對原比例需求誤差<1ng、需求次單位誤差<1/(10^12*2^32)kg。乾床沉積仍可能為原精確off-lattice庫存。廣延動量向零截至1e-15 m4/s，逐格數值impulse與摩擦/孔隙/海域分帳，非動量餘數回饋；仍有精確Fraction水/幾何及一階需求。無全固定精度或任意長時分母上界證明。
3000 seed58合成次ng供體E/B壓力例，9000收據mode 6764 feedback/2236 floor_cap，逆序一致、禁止入流信用及餘數等式；實際D/T亦逐步獨立重建。兩I46 snapshot獨立genesis，3×1ms持久化測試，逐格水/床/懸沙/孔隙/碳/動量/餘數帳exact，2 stale拒絕DB bytes不變，重開完整重播PASS。2 tests 15.621s；I57原版2 tests PASS 11.914s歷史head exact。
相同初始stock、獨立I57/I58兩歷史各10ms，39/114格；I57兩head與歷史exact。10ms最大分母bits 9523→158/11145→197；state bytes 69071→24005/142691→45134，receipt 188563→70056/410937→180142。十步最大單格abs懸沙差2.01645/2.60546ng、總床2.08004/1.89711ng、水5.35678e-16/4.99151e-16m3、床高1.04301e-14/3.53142e-14m；每步四類gross總量最大abs差7.59126/9.37612ng。單次計時I58 2.22593/2.97798s、I57 2.51536/3.10700s（僅step含pin，不含audit；非受控全引擎測速）。
同一I58歷史各延至30×1ms direct PASS，60逐步獨立收據核對exact，最大分母160/197bits，state max32078/59026 bytes、receipt max70959/206422 bytes，step累計7.00148/10.64981s，實際取消subunits=0；僅合成案例強制cap。30ms非持久重播或I57對照（對照10ms）；未測碳tag跨候選誤差、長期誤差預算、動態海岸/有限海域、真AMR/remap/subcycle、f4、新一秒或獨立環境。E017/E018/M0/M1 NOT_ADMITTED；I45原6.044779%/306證據與歷史FAIL保留，無拼接，未改門檻。下一步優先延長bounded候選並評估完整原始一秒、動量餘數與碳對照誤差、帳本重播成本，平行動態海域/有限庫存與濕異質AMR及M0/LC07；不重複已驗證短窗。無新唯一DB/私人封存。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I57 原生底床摩擦與10ms連續演化瓶頸（非正式准入）
報告 docs/m1_integration_i57_review.md。I56 handoff 86d5a37f6104d461afffad2b50254ae7718de75d。v0.11 170 SHA/CRC、I33 438 payload SHA/CRC、380凍結positive來源、I46 15 payload SHA/CRC及兩來源DB SHA/integrity/FK重新核對，I55/I56各三程式git blob exact；保留stage51，非fresh I36全DB恢復。參照原E017/E018及M0/LC07規格，Dots I46 VERIFIED_RESTORE、I45獨立證據與原v0.11遠端metadata一致，GPT遠端binary下載NOT_RUN。
新增 friction.py/native_friction.cjs/coast_friction.py，釘選M268 registry SHA與原生兩處同一Manning公式，原生dt、G、n=.025，水力後孔隙前，binary64係數轉精確Fraction乘廣延動量；逐格摩擦impulse與rho=1000的動能減少非負，分開face/drag/pore/reset動量帳。重用I56支付、I55分層、I48碳帳本；隔離I57 step body從I56精確派生並保持原I56不變，後續宜共同hook減少重複程式。1002係數例(1000 seed57+乾/靜)，與Python同式獨立計算max abs 2.220446049250313e-16，非法乾動量及零dt拒絕；非獨立完整物理解。
兩I46 snapshot獨立genesis，各2×1ms，39/114格，非零粗細面水32/16及床載8/8，非零耗散格步76/191，摩擦動能損失.003373675383522015/.0026197994803047017 J。逐格水/床/懸沙/孔隙/碳及動量重建exact，全局守恆，8 stale/超長拒絕DB bytes不變，重開重播exact。2 tests兩次PASS 10.774/10.468s，物理行含head一致；I56原版3 PASS 10.587s歷史head exact。不是總能量守恆或受控加速。
另window_probe.py兩解析度各連續10×1ms direct演化PASS(exit0)，不是持久重播。最大分母bits 181→9523/361→11145；canonical state bytes 24565→69071/58713→142691；單步receipt bytes 56401→188563/155561→410937。實測數值/存檔膨脹為長時間障礙，未推算一秒結果。下一步提高固定精度+守恆餘數回饋、誤差預算及receipt/replay成本優先度，保留I57 exact獨立對照，平行動態海域/有限庫存，後續濕異質remap/subcycle與M0/LC07；不重複短窗或降低原門檻。無動態連通、有限海域、真AMR/reflux、f4、新一秒、獨立環境或完整能量驗收；E017/E018/M0/M1 NOT_ADMITTED，I45及歷史FAIL保留。無新唯一DB/私人封存。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I56 床載與共同開口供體比例支付（非正式准入）
報告 docs/m1_integration_i56_review.md。I55 handoff 582dd8634c0defb74d4e3ea3eca8090368727fd8。重新核對 v0.11 170 SHA/CRC、I33 438 payload SHA/CRC、380凍結positive來源、I46 15 payload SHA/CRC及兩來源DB SHA/integrity/FK，I55三程式git blob exact。重用I54 stage51，非fresh I36全DB恢復；Dots I46 VERIFIED_RESTORE、I45獨立證據與原v0.11遠端metadata一致，GPT遠端binary下載NOT_RUN。
新增 coupled.py/native_b.cjs：直接重用釘選M268 registry WP capacity及原生shear、I55 E/D、分層及孔隙水、I51共同FV、I48 integer carbon stage及Ledger。以實際polygon face長度及法向投影計算B，排除牆與海域端；E/B對同開口活動層、D/T對同開口懸沙做精確Fraction比例支付，不借用同微步入流，將FV預計T收據換為唯一實際支付T，不改水/動量面收據。單一材料、總床碳混合tag，非原生整數水泥沙權威或逐packet碳。
兩I46 snapshot獨立genesis，各2×1ms，39/114格，非零粗細面水32/16及床載8/8，E .12345394986067829/.09640272792438266kg，D 4.1051524341203666e-5/1.7730899817685838e-5kg，B .0001819675870861939/.00020319061179531353kg，T .00979830397056714/.006817478500245672kg；逐格水/孔隙/床/懸沙/碳收據重建exact，全局庫存與動量帳本exact，8 stale/超長拒絕DB bytes不變，重開重播exact，兩來源DB未變。未細化原生非零B demand 2/7筆數值exact（共享原生材料公式，非獨立完整解）；3000 seed56合成開口供體測試，逆序支付exact、超額比例截限及禁止入流再支付、重複ID拒絕，非實際全海岸強制cap測試。
3 tests兩次PASS 7.757/9.107s，物理輸出含head逐字一致；I55原版4 PASS 7.974s及歷史head exact。未聲稱受控效能提升；本輪採原生材料快取及每face一份支付，尚有E/D和B兩次Node程序開銷。無摩擦、動態海域重連、有限海域、真AMR/remap/subcycle/reflux、f4、新一秒或獨立環境驗收；E017/E018/M0/M1 NOT_ADMITTED，I45 6.044779%/306重播、歷史FAIL及原門檻保留。無新唯一DB/私人封存。下一步原生摩擦及動量/耗散對帳、動態海域重連與有限庫存，濕異質remap/子循環，再原始准入及M0/LC07；不重複已驗證短窗。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I55 原生E/D與混合海岸分層動床/孔隙水候選（非正式准入）
報告 docs/m1_integration_i55_review.md。I54 handoff 55e491f0ed8b1e2073153b6f660327abfa5d5f02。GPT實際使用保留I54 stage51，核對I33 438 payload CRC/SHA、380凍結positive bytes、I46 15 payload CRC/SHA與兩DB原SHA/integrity/FK、v0.11 170 SHA/CRC及原E017/E018規格。非fresh I36全DB恢復；私人遠端binary下載NOT_RUN。Dots I46 VERIFIED_RESTORE、I45獨立證據/原v0.11遠端metadata一致。I53–54歷史證據保留。
新增integration/i55/layered.py及native_local.cjs：釘選M268 registry SHA並直接抽取原生E/D公式，重用I51幾何、R02共同FV及I48 opening donor integer carbon stage、Ledger。精確Fraction水/固體/分層幾何、整數碳；原生top-first活動層支付、phi=.4新沉積、target補充/重分類、孔隙釋放及有限地表充填、動床回饋下一微步、雨及固定stage海域reset。固定海域連通性在實際mesh重新檢查，不相容拒絕。T先占開口懸沙，D僅用剩餘，不得花費同微步入流/侵蝕；E受開口活動層限制。不同於原生E/B及D/T同步比例支付，尚無B、摩擦，非原生整數水泥沙權威；碳是總床混合tag非逐packet。初始孔隙整數轉換僅允許1ng誤差，演化後精確cap。無動態海域重連/有限海域、AMR/remap/subcycle。
兩I46 snapshot獨立相對時間0，各2×1ms，39/114格，mixed非零水32/16、非零床高變化cell-step16/24，侵蝕.12345394968961218/.09640272754409183kg，沉積4.105152432713769e-5/1.773089978286116e-5kg，孔隙釋放3.0562160161936403e-5/2.3868972267250633e-5m3，實際snapshot充填僅極小量；獨立合成缺水孔隙初始條件充填.000998160417073729m3。兩DB逐格水/懸沙/床/孔隙與碳收據重建exact、全局守恆與動量帳本exact，8 stale/超時長請求拒絕DB bytes不變，重開重播exact；兩來源DB不變。未細化原生網格對照220 E/D demand (44/176)最大abs差2.082e-17/1.735e-18kg，local demand容差1e-12 relative/1e-18kg absolute，非獨立完整物理解或正式收斂。負向活動層超額、非法碳、固定海域不匹配均拒絕。4 tests兩次PASS 7.239/5.910s，物理輸出含head逐字一致；I51原版3 PASS 2.396s及原head不變。初步3測試PASS但test DB讀取connection ResourceWarning，已修正closing；首次探索import缺少argv拒絕，無物理FAIL。無對照加速；未執行本候選半步/長時/f4/原始一秒或獨立環境。E017/E018/M0/M1 NOT_ADMITTED；I45 6.044779%/306重播及歷史FAIL保留。無新唯一DB/私人封存。下一步B實際共享face需求及E/B、D/T共同開口供體，摩擦與海岸重連/有限海域，再異質濕床安全remap/子循環及M0；不重複已驗證短窗。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I54 完整候選回歸與2:1子循環/網格轉換聯合閉環（非正式准入）
報告 docs/m1_integration_i54_review.md。I53 handoff 1b5d434dfb6f4ccc83be54730d5d00b209f8c355。GPT從保留I33 ZIP及I46 ZIP以原I53 prepare.py實際組裝 through49 (11 blobs)及through51 (17 blobs)，380凍結來源與5 I46選取成員；初次I51本地轉錄兩檔雜湊不符，釘選正確拒絕，修正為原始blob後組裝通過，未改歷史程式。v0.11 170 SHA/CRC、I33 438 payload與I46 15 payload SHA/CRC PASS，兩I46 DB SHA/integrity/FK及完整380來源測後不變。非fresh I36全DB恢復，私人二進位遠端回讀NOT_RUN；Dots I46 VERIFIED_RESTORE、I45獨立證據/原v0.11遠端metadata一致。
Python3.13.5/Node22.16.0/SQLite3.46.1，I48/I49/I50/I51原版12/12 tests PASS (3.484/20.734/.465/3.231s)，I48與I49最終head和既有結果exact。I50唯讀重核12事件80微步9600水面收據3375父格scalar，506 split-face水/163碳面非零；另2ms實際原生回歸。I51 f1/f2實際各3ms，39/114格，mixed水48/24、內部子面48/24、gross碳976793377/226778466ng、海域碳出口748208675/174666058ng，兩head與原歷史exact；半步screen不變。這不是跨解析度一秒新驗收或全引擎加速。
新增test_joint_loop.py實際重用I49 SubcycleEpoch/I48 Ledger及fixture，兼容床5事件advance/refine/advance/coarsen/advance，ratio2、6水力微步，15→22→22→15→15格，epoch2/1.5ms，碳2321428571422ng，三次非零碳支付1071416/1072376/1071920ng；水/固體/碳庫存exact，stale拒絕5，重開重播exact。兼容乾高床patch的mixed非零交換=0；另濕異質床2事件細化及ratio2演化，10非零mixed交換、1428544ng碳支付，禁止異質粗化，2 stale及1非法粗化拒絕，DB bytes不變，重播exact；不可將兩案例拼接為濕混合閉環。兩次完整聯合測試stdout byte exact，首次wall5.042s。新增測試與6份原始輸出blob本地遠端exact。無物理係數改動、無正式啟用、無新唯一DB/私人封存；E017/E018/M0/M1 NOT_ADMITTED，原I45 6.044779%候選/306重播、M34/I27、歷史FAIL保留。下一步直接接原生分層局部源項/有限供體與孔隙幾何到共同海岸支撐，濕異質安全remap及真實粗細交換閉環；不重複已驗證短窗，M0/LC07剩餘前置。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I53 歷史候選來源接回與可重現組裝（非正式准入）
報告 docs/m1_integration_i53_review.md。I52 handoff 起點 65ec84a6db27aa570520d22878d28682f718a156；I51 歷史程式提交 b904f4a9e690d2d30f2274fbc75969baf9c42f88 的 tree 完整，與原 handoff 交接樹分離。原樣接回 I46–I51 17 程式/測試/結果及 6 報告，共23既有 blobs，不覆寫任何既有相異路徑，不改 main 或歷史 dev。I52 內容及既有政策保留。
本輪實際核對 v0.11 170 SHA/CRC；I33 archive SHA/CRC/438 payload exact，I34–I36 archive CRC/35+24+27 payload exact且無 positive/ 修改，抽取380凍結來源；不是 fresh I36 DB 增量重建。I46 archive CRC/15 payload、兩 DB SHA/integrity/FK PASS，I46三公開程式blob與封存 exact，實際 check_sources PASS。遠端 I46 Dots VERIFIED_RESTORE、I45 獨立證據、原v0.11附件metadata exact，GPT私人遠端二進位回讀 NOT_RUN。公開 dev 與凍結 source 仍有不同 blobs，不替換核心。
新 integration/i53/prepare.py 對 I46–I51 共17 public blobs釘選、驗證封存及選取成員、拒絕相異來源與既有目的目錄，將 base/positive、overlay、i46/candidate 分開 staged；須使用獨立無並行寫入的目的目錄。實際本地組裝 through47（5 public blobs、380來源、5 I46選取成員）PASS，原封存SHA不變。I47 原版程式及測試本地git blob exact，3/3回歸（3000 seed47）在 staged 環境實跑，15→22→15格，碳2357142857130ng、殘差0ng；負向缺件/篡改/已存在目的地均拒絕。正式 test_prepare.py raw 3.3961s，物理測試0.755s，非對照加速。I48–I51 完整本地組裝/演化、原生分層動床、新一秒/新LC07 NOT_RUN；本輪只解除來源交接阻礙，不改物理係數、正式准入或歷史FAIL，E017/E018/M0/M1 NOT_ADMITTED。無新唯一DB/私人封存。下一步用匹配環境完整組裝及回歸 I48–I51，再接原生分層源項/供體收據、動床與 M0/LC07。提示詞VALID，不刪、不付費。


## 2026-12-17｜M1-I52 M0/LC07 乾淨程序與故障恢復候選（非正式准入）
報告 docs/m1_integration_i52_review.md。以 I51 為父交接，轉向尚未完成的 M0/LC07。GPT 本輪從 Library 原始 I33–I36 分卷與增量實際恢復 469→491→516，所有成員雜湊與三 DB integrity/FK PASS；原 v0.11 170 SHA/CRC、I46 15 payload/2 DB 雜湊/CRC PASS；匹配 Python3.13.5/Node22.16.0/SQLite3.46.1 實跑 I46 7+5 命令重播 exact。I36/I46 全部成員前後 unchanged。Dots I46 VERIFIED_RESTORE、I45 獨立證據與原始封存遠端 metadata exact；GPT 遠端二進位回讀 NOT_RUN。
LC07 實際重用 schema19 World/Inbox/recover_copy/core_recovery_audit 及 road_natural；初始舊 SOURCE_MANIFEST 核對拒絕（3 檔與封存不同），改用獨立釘選 I36 最終清冊之完整 positive 380 成員，不改凍結來源。兩份乾淨來源副本、隔離 Python -I -S -B、256MiB 位址空間/15s CPU 每程序、socket audit guard（非 OS 斷網），各執行海面命令與 1ms 演化。提交前/提交後/接收後未 ack 三次真實子程序退出81/82/83；rollback、重送、stale拒絕、checkpoint、outbox exactly-once 接收及邏輯恢復 exact；兩次四指紋相同，水/固體0ng，2接收事件。兩次 wall 0.7114/0.6679s，父程序 RSS 21928/21932 KiB，非全引擎測速。三負控制 missing/tampered/unexpected 均拒絕，合成 secret canary 未出現在輸出。source/test/result blob 與本地 git hash exact。
I51 source/report branch path 404、handoff tree 未列 integration；可由已記錄 I51 commit/file blob 查到部分來源，須先核對完整依賴，未修改 I51 物理。LC07 真實斷網低配設備、獨立環境、正式安裝/全部 M0 條件 NOT_RUN；E017/E018/M0/M1 NOT_ADMITTED，M34/I27/歷史 FAIL 與原 10% 不變。無新唯一DB/私人封存。下一步核對 I51 完整來源鏈後接原生分層局部源項/供體收據、動床、remap/subcycle；並推進 M0/LC07 剩餘前置。提示詞 VALID，不改 main、不刪、不付費。


## 2026-12-17｜M1-I51 實際海岸混合網格地表FV、固定分層床/海域（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b904f4a9e690d2d30f2274fbc75969baf9c42f88/docs/m1_integration_i51_review.md 。I46 Dots VERIFIED_RESTORE，I45匹配環境306/306及獨立證據附件metadata exact，v0.11 VERIFIED_REMOTE_BYTES；Node24歷史FAIL保留。GPT重用I36 516成員、3 DB SHA/integrity/FK PASS；I46 15 payload/2 DB SHA/integrity/FK、ZIP CRC/15 SHA及外清冊exact，v0.11 CRC/170 SHA PASS。非fresh delta重建/私人遠端binary下載NOT_RUN。 
實際重用I50 geometry/view、R02 subcycle_bed同步step、I47 partition、I48 stage、Ledger，I46兩實際snapshot各自獨立新genesis（50/30ms來源、相對時間0、不拼接歷史）。保留固定原生分層床/孔隙/target/datum、固定海域mask/level及投影target；R02北向q轉換，水m3/懸沙kg精確Fraction、整數碳ng，有限開口供體、共同面收據、動量wall/bed/reset對帳，名義降雨10g/m2/s以精確體積支付，拒絕原生非零rain debt，海域無限庫存reset與水/泥沙/碳出口。非原生整數水泥沙權威，無動床/孔隙交換/海域重連/真正AMR/reflux/不等時間子步。
f1 39格、f2 114格，各3筆×1ms實際物理；非零混合面水48/24、同父格內部細面48/24；gross碳976793377/226778466ng、海域碳出口748208675/174666058ng；CFL0.1048205117303079/0.16324366943240154；水/泥沙/碳含源匯殘差0、動量對帳exact，固定層與孔隙不變。12次stale/超長拒絕DB bytes不變、兩DB重開重播exact，來源DB雜湊不變；3 tests PASS 2.680s，I50 3 PASS .370s。半步同支撐局部1% screen（開口量正規化L1）f1 water/susp/carbon 1.1580608125821399e-5/0.00012666696217414117/6.57737594432928e-9，f2 1.5829139011846132e-5/0.00029444043761316476/1.8346688563345705e-9；非跨解析度或獨立求解器、非正式E018容差，原10%不變。source/test blob本地遠端一致，無新唯一DB/私人封存，無對照加速。
全功能原生啟用仍BLOCKED，E017/E018/M0/M1 NOT_ADMITTED；f4、動床/孔隙、remap/subcycle、1s、M0/LC07 NOT_RUN。M34/I27及歷史FAIL/NOT_RUN保留。下一步優先重用原生分層局部源項及供體收據、動床耦合，再共同網格轉換/子循環及M0/LC07；不重複固定床短窗口。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I50 原生海岸與R02共同幾何支撐/實際收據接口（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/36a16fdd1ccd58226d21bf4a7ca3728286e9c616/docs/m1_integration_i50_review.md 。I46 Dots VERIFIED_RESTORE、I45匹配環境306/306及獨立證據附件metadata exact、v0.11 VERIFIED_REMOTE_BYTES，Node24歷史FAIL保留。GPT重用I36 516成員、3 DB SHA/integrity/FK PASS；I46 fresh 15 payload/manifest/2 DB SHA/integrity/FK PASS，I46 ZIP CRC/15 SHA exact，v0.11 CRC/170 SHA PASS；非fresh delta重建/私人遠端binary下載NOT_RUN。
實際重用R02 Patch/stitch/edge_index、I32 face/verify及I46 account，建立5m×5m原生支撐映射，twice-mm精確面積/父格/面strip覆蓋，9種幾何組合（f1/f2/f4各3 mask），2細化父格25→39/100→114/400→414、60/220/840 native faces，各8 split faces、16 internal child faces。原生水ng→m3、固體ng→kg、按父格均勻假設精確分數診斷投影，保持active/substrate有序封包、target、碳、q×area；q原生分量未聲稱座標旋轉，海域、rain remainder、出口帳本仍原核心權威。不將粗面收據任意拆為細面物理通量。
I46兩DB唯讀核對12歷史事件、80已執行微步、9600水面收據、3375父格scalar對帳（水總/床/懸沙/雙碳池）、506非零split-face水收據、163非零碳面支付（不限split），逐格散度、降雨/海域出口及I46 account交叉一致；DB SHA不變，無新歷史物理重播。另fresh f1實際海面5000→0mm後2ms演化，375對帳/6非零split-face水收據，3 tests PASS0.337s，篡改牆面水收據、invalid mask及factor拒絕。source/test遠端blob與本地一致。無對照效能、full suite/CI。無新增唯一DB/私人封存。
明確BLOCKED_NATIVE_OPEN_LAYERED_PHYSICS；不可把原生分層泥沙、不同孔隙率、active target、海域reset與降雨帳本默默轉成R02單床閉域。尚無實際細面演化或原生AMR/reflux，未跑新LC07/M0。E017/E018/M0/M1 NOT_ADMITTED，歷史FAIL/NOT_RUN、M34/I27保留。下一步優先原生共同面物理provider及M0/LC07正式前置，不再追加唯讀變體。提示詞VALID，不改main、不刪、不付費。


## 2026-12-17｜M1-I49 E018雙時間子步與R02動床/整數碳持久整合（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/23699b002d50012d994773e6f6b38972877c618b/docs/m1_integration_i49_review.md 。I46 Dots VERIFIED_RESTORE，兩Release附件size/SHA一致；I45 Dots獨立證據附件metadata一致，匹配環境306/306保留，Node24歷史FAIL保留。GPT本地I33–I45 ZIP/I45外清冊驗證、I46 ZIP/JSON/15 payload CRC/SHA exact，重用I36 516成員、3 DB SHA/integrity/FK PASS；v0.11 CRC/170 SHA PASS。非fresh delta重建，GPT私人遠端binary下載NOT_RUN。
重用E018 subcycle_bed、R02 _advance動床/孔隙/乾沉積、I48 carbon transport/Ledger。ratio2細水力每250000ns刷新，粗預測每500000ns刷新，廣延量shadow stock每步更新；同一面收據、混合面積分暫存對帳、區域及動量原審核。非獨立粗通量加reflux、非完整非同步運算/原生I32 AMR；粗面仍每微步計算。15格非平坦濕網格2窗口1ms、4微步、15非零混合面交換、14粗格中間變化觀察、CFL0.005940476156951013，碳總2357142857130ng殘差0，gross內部碳12708470ng；另直接實跑混合面15筆碳963458ng。SQLite重開重播exact、6拒絕DB byte不變，head0a5d0be009d68e518b1e002a03f70b5b216e9cdefdc8421cdce41681b4c8068e。ratio1與I48原物理/碳收據exact（新增sync audit除外）；半步同網格同步參考局部1% screen通過，ratio2 surface/susp/bed/pore/carbon normalized L1為1.9628449556603523e-7/1.0811363670434998e-7/5.194615726269064e-10/9.263545280505298e-13/3.77660606062666e-9。非獨立求解器/正式E018容差，不改原海岸10%。I49 3 tests PASS26.860s，I48 3 PASS3.574s，source/test local/remote blob exact。無對照加速；暫存DB公開可重建無新私人封存。I49 remap dispatch接入但ratio2+remap整閉環NOT_RUN；未完成原生海岸支撐轉換、溶解/孔隙碳、異質濕床安全粗化、有限海域、完整1s、M0/LC07。E017/E018/M0/M1 NOT_ADMITTED，M34/I27、歷史FAIL/NOT_RUN不變。下一步優先共同海岸支撐與M0/LC07，不重複微窗。不改main、不刪、不付費。提示詞VALID。


## 2026-12-17｜M1-I48 R02整數固態碳持久演化/細化/粗化閉環（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/06a3ff1a15347b94b4fc6abd6ce68156bbc53959/docs/m1_integration_i48_review.md 。I47為起點，I46私人PENDING_TRANSFER（最新Release未見），I45 Dots匹配環境306/306獨立執行保留，Node24失敗不刪。I46本地ZIP SHA/CRC/15 payload exact PASS；重用I36，516成員及3 DB SHA/integrity/FK PASS；v0.11 CRC/170 SHA PASS。
實際重用R02 MorphModel/Ledger、I47 remap/partition、原advect/exchange carrier audit；精確kg→ng，整數碳開口供體群以移動/留存一同分配，禁止借入當期credit，容量不足拒絕。與I46 floor outgoing規則不同，尚無捨入誤差預算或跨核心等價證明。五筆持久事件advance/refine/advance/coarsen/advance，15→22→22→15→15格，epoch0→1→2，1.5ms，碳2321428571422ng、殘差0，三次非零內部碳支付1071306/1072268/1071812ng；直接物理模型state/receipt逐筆一致。乾燥高床patch細化粗化，相鄰濕patch演化；實際濕潤異質床粗化拒絕、原DB byte不變。五stale、重開重播、重新hash偽造、飽和容量/超支/新credit拒絕通過。I48 3 tests兩次PASS 3.671/3.512s，I47 3 tests PASS 0.872s含3000 random。source/test blob本地遠端一致。無對照加速，暫存DB可重建，無新私人封存；I46與Dot獨立證據仍須確認保存。不含原生I32 AMR、濕床演化後安全粗化、溶解/孔隙碳、碳反饋、不等時間子循環或完整碳1s收斂。E017/E018/M0/M1 NOT_ADMITTED，M34/I27與歷史FAIL/NOT_RUN不變。下一步重用E018子循環並接入動床/整數碳收據，保留原海岸support轉換和M0/LC07缺口。提示詞VALID。


## 2026-12-17｜M1-I47 R02實際remap整數固態碳接口（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1c57536af9e801a37ca0103b544d38d0d9e51a4f/docs/m1_integration_i47_review.md 。中斷恢復：I46程式/報告/三交接及私人索引已保存；I46 ZIP/外清冊本地SHA、15 payload/CRC/exact coverage PASS，私人PENDING_TRANSFER（Release未見）；I36 516成員及3 DB SHA/integrity/FK PASS，原v0.11 CRC/170 SHA PASS，重用恢復點。I45 Dots匹配運行環境306/306 PASS沿用，Node24失敗保留；非獨立求解器/硬體證明，Dot獨立證據bundle遠端未見。
I47實際重用R02 MorphModel remap/groups/take，kg精確分數→ng，固態碳整數分配，每父網格/每池守恆、穩定餘數、子格容量約束、失敗不改原輸入。15→22→15格實際細化粗化、物理收據與原模型一致、時間0不變/epoch0→1→2、無演化roundtrip物理及碳完全恢復，碳2357142857130ng、殘差0。3 tests兩次PASS（0.825/0.762s，3000 random seed47）；拒絕stale/負碳/實際1ng分至8個不足1ng容量子格，未降低門檻。公開source/test blob與本地一致。不是I32原生AMR，不含細化後演化、持久remap事件、整數碳動態輸運、溶解/孔隙碳、E018或正式驗收；無新DB/私人封存；I46尚須Dots傳輸。E017/E018/M0/M1 NOT_ADMITTED，歷史FAIL/NOT_RUN、M34/I27不變。下一步接入同一R02演化及remap持久帳本，明確海岸support/units轉換，再E018與M0/LC07。不改main、不刪、不付費。提示詞VALID。


## 2026-12-17｜M1-I46 固態碳收據集中整合（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/652b0fdc4687ad8d03e4e232a87e7aed9bb826ec/docs/m1_integration_i46_review.md 。程式/測試/環境診斷提交553cb356d6b966fc547855333aaaf8f79a97a816，三blob與本地實測一致。I45 Dots VERIFIED_RESTORE，原v0.11 VERIFIED_REMOTE_BYTES；GPT本地13 ZIP及I45外清冊size/SHA/CRC/exact coverage/all member SHA PASS，重用I36非fresh delta重建，516成員及三DB SHA/integrity/FK前後一致；原v0.11 CRC/170 SHA PASS，直接私人Release下載NOT_RUN。
Dots獨立工作區不同Node24.24.0/Python3.12.16初始收據FAIL，首不一致6/4/4，持久5/3/3；空目錄匹配Node22.16.0/Python3.13.5/SQLite3.46.1重新實跑102/102/102（共306筆、1s各），三最終證明/state/chain與I45 pins一致、水固體殘差0ng、6.0447790169429215% strict shrink PASS。交叉版本首失敗控制：Node22+Python3.12 3/3 exact；Node24+Python3.13 3/3 mismatch，差異隨Node版本於此控制成立，非普遍可攜性。PASS_SEPARATE_EXECUTION_ENVIRONMENT（Dots索引證據，GPT未下載新原始證明/日誌、未核實底層硬體；非獨立求解器）。新Dot證據bundle 1006044 bytes SHA42860818db43790430aaf1f7e196a05ab421d862a502f68d3e079a62ad7c5ebc，21 payload，遠端Release保存待核。
公開dev五個依賴blob與凍結I36不同，不覆蓋歷史；I46在integration/i46 opt-in，exact依賴釘選，重用I32 apply、R02 take和Ledger。開口供體群有限預算、整數ng固態碳、群總量floor+穩定最大餘數分配；碳為泥沙成分（不重複固體），床層總量混合、懸沙碳、海域出口累計；零時長海面事件與物理步共用持久化帳本。初始11ms靜水夾具無非零碳搬運FAIL保留；原海面5000→0再實跑f1 50ms/7命令、f2 30ms/5命令，E65 D59 B49 T114 ocean92，實際dry0/合成dry PASS。3/3測試（3000隨機、seed46）、最終18.945s（非對照測速）；物理收據/狀態與direct apply一致、拒絕stale及不重複支付、兩DB重新開啟；新ZIP解壓12命令重播及所有成員前後雜湊一致，兩碳殘差0ng。未完成床層分層碳、溶解/孔隙碳、反應、反饋、有限海域、原生AMR、E018同步及完整1s/f4候選。E017/E018/M0/M1 NOT_ADMITTED，原M34、I27 29/29、歷史15.7249046% FAIL、331E/13PLAY NOT_RUN、E299 BLOCKED保留。
I46獨立候選ZIP M1_I46_solid_carbon_CANDIDATE.zip 270613 bytes SHA8f1da2c023dbfcab4cd3a0ab1490d60f386386c06db716836ecdba66668d5eda，15 payload，內清冊SHA3b496ac84b42779b9cad61569b132a0173779a564f7b3f269f5b8699d408e4e3；外清冊7770 bytes SHAa30e08b676eea9812cbff1144e7022feeb4588fab636f9fc600dce8cb9d1c691。兩候選DB非I36 delta，PENDING_TRANSFER、不分卷；I33–I36凍結依賴/I37–I45歷史保留。下一步整合精確I32/I36可重建來源鏈、既有E017守恆remap/E018共同面時間子循環與M0/LC07；不再重複I45本地或匹配版獨立全重播，不降低門檻、不改main、不刪資產、不付費。提示詞VALID。


## 2026-12-17｜M1-I45 三解析度完整本地物理重播306/306（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1983ccaa65af5471f3adbf12fc45bb07ef089bd5/docs/m1_integration_i45_review.md 。I44 Dots VERIFIED_RESTORE，兩遠端附件size/digest exact；原v0.11完整ZIP Dots priority VERIFIED_REMOTE_BYTES（遠端回讀/171 entries/170 SHA PASS），GPT metadata exact、本地CRC/170 SHA PASS、直接遠端二進位下載NOT_RUN。十二ZIP I33–I44及I44外清冊size/SHA/CRC/精確成員集合/全部payload SHA PASS；重用前輪I36（非fresh delta重建），516 payload前後一致、三DB SHA/integrity/FK PASS。首次相對路徑查找I43失敗，修正後通過。
同I32/I37 runner，粗中102/102不重算，細90→102（880→1000ms），新增12筆實際完整收據/chain/outbox/checkpoint/final state吻合，合306/306、剩0。單一300s預算批次286.684278103s正常exit0，初始工具wrapper逾時但唯一worker持續完成；無可比測速。I37–I44歷史前綴exact，粗中證明byte不變，三factor budget0 PASS（零新物理），4項positive packet回歸（含3000 random）PASS。
本地完整重播PASS；三factor final state/chain exact，水/固體殘差均0ng；重播最終exports ng 2638658845511770/3409793306406027/3629168523823614，gap 771134460894257→219375217417587，relative6.0447790169429215%，strict shrink及10% PASS。CI/full suite/獨立host NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED，歷史15.7249046% FAIL、M34 formal/I27 selected29/29及E299 BLOCKED保留。無新核心或正式啟用。
I45 evidence ZIP 1006711 bytes SHA aedfd2d40bbb53cddc9588415887162eff87f1bf3b082b835f759dfc41ff0578，13 payload CRC/SHA/coverage PASS，內清冊SHA 5ea12e88b42e11d71380101e3acc4b9d72298b2f93e2bd17fe8d89ab2cd56706；外清冊6395 bytes SHA 5088a32d692919d5887597344b6abee5e073b0f47d60ee2b3ba2a38e98cdec12。新ZIP解壓read-only final audit byte exact。I33–I36世界/I37–I44歷史依賴，無DB delta/分卷，PENDING_TRANSFER。下一步停止本地續算，獨立host空證明目錄從genesis實跑並行M0/LC07及E017/E018既有候選集中整合。不刪資料/付費/改main。提示詞VALID。


## 2026-12-17｜M1-I44 細網格物理重播880ms（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/585869db1ebe755448ad5f5fbd335524fc67140e/docs/m1_integration_i44_review.md 。I43 Dots VERIFIED_RESTORE，兩遠端附件size/digest exact；原v0.11完整ZIP遠端Release metadata exact，原始索引仍待回讀確認；GPT直接遠端二進位下載NOT_RUN。GPT本地十一ZIP及I43外清冊size/SHA/CRC/精確成員集合/全部payload SHA通過；重用前輪恢復的I36（非本輪fresh delta重建），516 payload前後完全一致、三DB SHA/integrity/FK PASS；原始v0.11 CRC/170 SHA PASS。
同I32/I37 runner，粗中102/102不重算，細86→90（840→880ms），新增4筆實際完整收據/chain/outbox/checkpoint吻合，合294/306，剩12筆。首次12s預算僅前置（14.174841171s），55s預算工具逾時持久87、budget0驗證後兩批18s預算正常完成88/89（30.732621346及29.952223121s），下一批逾時持久90；兩正常正向批共60.684844467s，不含逾時與零命令批次，非測速。I37–I43前綴exact，粗中證明byte不變；三factor budget0及新ZIP解出後重核PASS，零新物理。無新核心/啟用/實測加速，原I36 forward gate6.0447790169429215%及strict shrink true沿用；CI/獨立host/full suite NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED，M34 formal/I27 selected29/29、歷史15.7249046% FAIL及E299 BLOCKED保留。
I44 evidence ZIP 914634 bytes SHA485d5871d09df9423f6fe49bc5b23fe079377cd412af4a3fe3c4b98ca0ecb81a，17 payload CRC/SHA/coverage PASS；內清冊SHA c36a5005db02800a29fbfc6912f969cf841ee8e571fb18e956b680450f5ddd58；外清冊4940 bytes SHA a93b3c1fcf8271a65953593697b8533cc62efd9e40ca3234fa4657823e3efa40。I33–I36世界及I37–I43歷史依賴，無DB delta，不分卷，PENDING_TRANSFER。不重傳已驗祖先、不刪資料/付費/改main。下一步只續細880→1000ms，12筆，再獨立host及原准入。提示詞VALID。


## 2026-12-17｜M1-I43 細網格物理重播840ms、找回原始v0.11（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8844266fa7c981d6fda95a49d64c7912405445eb/docs/m1_integration_i43_review.md 。I42 Dots VERIFIED_RESTORE，兩遠端附件size/digest exact，GPT直接遠端下載NOT_RUN。GPT本地I33–I42十ZIP及I42 JSON大小/SHA、CRC/精確成員集合/全部payload SHA與歷史重播前綴通過；fresh I34/I35/I36恢復469/491/516，全部516 payload前後不變，三DB SHA/integrity/FK PASS。找回原始v0.11完整ZIP 5281189 bytes SHA2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99，CRC及170列明SHA PASS，重讀05/78。
同I32/I37 runner，粗中102/102不重算，細82→86（800→840ms），新增4筆完整物理收據/chain/outbox/checkpoint吻合，合290/306，剩16筆；單一90s預算批次完成107.725969417s，非控制測速。streaming前置不支援、合併恢復逾時後續I36成功、首次重播工具逾時無新持久命令，budget0核對82後續跑成功。三證明budget0及fresh ZIP解出後重核PASS（無新物理命令）；I42前綴102/102/82 exact、粗中證明byte不變。無新核心/正式啟用/實測加速，I36原forward gate6.0447790169429215%/strict shrink true沿用；CI/獨立主機NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED、M34 formal/I27 selected29/29、歷史15.7249046% FAIL及E299 BLOCKED保留。
I43 evidence ZIP 902718 bytes SHAabdf34c39c181f770d55e7b54ee5b5955e46f7a07b1f53d937791a54a6e5cdf6，13 payload CRC/SHA/coverage PASS，內清冊SHAe0d4ca0f7bf8bdc39ea0686a2c8d9504e65d7a44cbeb2ddac841bd724b4daf14；外清冊4705 bytes SHA46d38e9d84ee8f0055d12fdf37657cee8d2696ef8025386d99d0577c8d03fb2e。I33–I36世界及I37–I42歷史依賴保留，無DB delta、不分卷，PENDING_TRANSFER；原始完整ZIP遠端保存尚未確認，另行核對備份。不重傳已驗祖先、不刪資料/付費/改main。下一步只續細840→1000ms，16筆待算，再獨立host及原准入。提示詞VALID。


## 2026-12-17｜M1-I42 細網格物理重播800ms（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/66fb15f235f729d3461e403c74a3eeb5123ef895/docs/m1_integration_i42_review.md 。I41 Dots VERIFIED_RESTORE，兩遠端附件大小/SHA metadata exact；GPT遠端二進位下載NOT_RUN。GPT本地I33–I41九ZIP大小/SHA、I41 JSON及I37–I41 evidence CRC/SHA/exact coverage；fresh I33→I34→I35→I36恢復469/491/516，凍結I36全部516 payload及精確成員集合重核，三DB SHA/integrity/FK PASS。原v0.11完整ZIP未取得，參照保存05/78及原政策。
同I32/I37 runner，粗/中102/102不重算，細72→82(700→800ms)，10筆新完整收據/chain/outbox/checkpoint吻合，合286/306，剩20筆。6個物理批次全部正常完成，合130.202890591秒，非walltime或加速比較；12/16秒預算保留原子命令餘裕。一次streaming前置呼叫不支援，未執行物理。I41前綴102/102/72 exact，粗中證明byte不變。三證明budget0及fresh ZIP解出後再核PASS（零新物理命令）。無新物理核心/正式啟用/實測加速；I36原forward gate6.0447790169429215%/strict shrink true沿用，尚非全factor重播。CI/獨立主機NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED，M34 formal/I27 selected29/29、歷史15.7249046% FAIL及E299 BLOCKED保留。
I42 evidence-only ZIP 862373 bytes SHAac08aa2b05be9f8adb446aff94b5c1587a89f2f4ee0ec1f5dcd9244b1681bb31，14 payload CRC/SHA/coverage及fresh證明核對PASS，內清冊SHA73c6078cb247d153ed18d1a9da1313c607ec24e18fa81743925165c59be98146；外清冊4377 bytes SHA2e1bf9c04f3df5e16080ce7745067e2a29cc429600d330cdd34f3843a95010ff。I33–I36世界依賴、I37–I41歷史證據保留，無DB delta，PENDING_TRANSFER，無需分卷，不重傳已驗祖先。不刪資料/付費/改main。下一步只續細800→1000ms，20筆待算，再獨立host及原准入。提示詞VALID。


## 2026-12-17｜M1-I41 細網格物理重播700ms、重新恢復世界（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2fd4b5b3c6f512a41f500e89300ab5f6dac23ebf/docs/m1_integration_i41_review.md 。I40 Dots VERIFIED_RESTORE，兩遠端附件大小/SHA metadata exact；GPT遠端二進位下載NOT_RUN。GPT本地I33–I40八ZIP大小/SHA、I40 JSON/16 payload/CRC/coverage；fresh I33→I34→I35→I36恢復469/491/516，凍結I36全部516 payload及精確成員集合重核，三DB SHA/integrity/FK PASS。原v0.11完整ZIP未取得，參照保存05/78及原政策。
同I32/I37 runner，粗/中102/102不重算，細62→72(600→700ms)，10筆新完整收據/chain/outbox/checkpoint吻合，合276/306，剩30筆。9個物理批次全部正常完成，合170.852616135秒，非walltime或加速比較；12/16秒預算保留原子命令餘裕。streaming呼叫不支援、一次工作目錄尚未建立而未執行物理，修復後正常。I40前綴102/102/62 exact，粗中證明不變。三證明budget0及fresh ZIP解出後再核PASS（零新物理命令）。無新物理核心/正式啟用/實測加速；I36原forward gate6.0447790169429215%/strict shrink true沿用，尚非全factor重播。CI/獨立主機NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED，M34 formal/I27 selected29/29、歷史15.7249046% FAIL及E299 BLOCKED保留。
I41 evidence-only ZIP 773474 bytes SHA37c20b93b6b62ba491c830876af8167578c22b716bf6933c5b5a7e94f0e287a1，17 payload CRC/SHA/coverage及fresh證明核對PASS，內清冊SHA28251ed7420e617a47850ea1b2c2981d40309fbdd327ad1438bfde68ef14c4f5；外清冊4112 bytes SHA0505d1e4543d6e8544fd7e0af7be23e6af3ec439ff32eddd1010d36b362670b9。I33–I36世界依賴、I37–I40歷史證據保留，無DB delta，PENDING_TRANSFER，無需分卷，不重傳已驗祖先。不刪資料/付費/改main。下一步只續細700→1000ms，30筆待算，再獨立host及原准入。提示詞VALID。


## 2026-12-16｜M1-I40 細網格物理重播600ms（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/389ccf1236cf041970b56b6c52d11c8c01e551ff/docs/m1_integration_i40_review.md 。I39開工及收尾均PENDING_TRANSFER，未見Release；I33–I38 Dots VERIFIED_RESTORE保留。GPT本地I33–I39七ZIP大小/SHA、I39 JSON/18 payload/CRC/coverage/三證明pins及凍結I36全部516 payload核對；本輪重用已恢復I36，不冒稱fresh祖先恢復或遠端二進位下載。原v0.11完整ZIP未取得，參照保存05/78及政策。
同I32/I37 runner，粗/中102/102不重算，細52→62(500→600ms)，10筆新完整收據/chain/outbox/checkpoint吻合，合266/306，剩40筆。7批中5批完整回報共120.896517601秒，不含2逾時批次（59/62筆已原子保存）；59筆budget0驗證後續跑，終點三證明budget0及fresh ZIP解出後再核PASS（零新物理命令）。streaming呼叫不支援未執行。I39前綴102/102/52、三DB SHA/integrity/FK及全部516 SHA unchanged。無新物理核心/正式啟用/實測加速，I36原forward gate6.0447790169429215%/strict shrink true沿用，尚非全factor重播。CI/獨立主機NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED，M34 formal/I27 selected29/29、歷史15.7249046% FAIL及E299 BLOCKED保留。
I40 evidence-only ZIP 690227 bytes SHA14956681b4e325ec746db17939b3b900531fbee2bcc5fa6b3ed4182b78d9a38d，16 payload CRC/SHA/coverage及fresh證明驗證PASS，內清冊SHA b64458e6cb622b6d50b5aed11fcb96463eafc8b277a758e8a7a6878e6825d225；外清冊3910 bytes SHA8c9e216a5918c039093370e687136e4329fd4f71cbcad8628cb8a6d76cc51db4。I33–I36世界依賴、I37–I39歷史證據保留，I39另待備份，I40 PENDING_TRANSFER，不重封DB/分卷/刪資料/付費/改main。下一步只續細600→1000ms，40筆待算，保留單批原子命令時間餘裕，分析核對開銷而不弱化檢查；再處理獨立host及原准入。提示詞VALID。


## 2026-12-16｜M1-I39 細網格物理重播500ms，恢復中斷證據（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/12c6a409bfa9818a916e46570b3d8d0d0c61423b/docs/m1_integration_i39_review.md 。I38 Dots VERIFIED_RESTORE，兩附件metadata exact，GPT遠端二進位下載NOT_RUN。GPT本地I33–I38六ZIP SHA及I38 JSON/27 payload/CRC、凍結I36全部516 payload及I38前綴核對。原v0.11完整ZIP未取得，參照保存05/78及原政策。
找回先前中斷3批實際物理命令8筆（310→390ms），本輪7批新增11筆（390→500ms），同I32/I37 runner，粗/中102/102不重算，細52/102，合256/306，剩50筆。10批累計195.627137016秒，本輪138.703577388秒，非walltime/加速比較。三DB integrity/FK及全部516 SHA unchanged、I38前綴102/102/33 exact。新物理命令完整收據/chain/outbox/checkpoint吻合。三證明budget0及新ZIP解出後再核PASS（零新物理命令）。I36原1s gate6.0447790169429215%/strict shrink true沿用，尚非全factor重播；CI/獨立主機NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED、M34 formal/I27 selected29/29、歷史15.7249046% FAIL及E299 BLOCKED保留。未改物理核心或啟用。
I39 evidence-only ZIP 606630 bytes SHA a0960186574df1ebcc59b42555fc02d57b87cf71e87756e276880c75a994d697，18 payload CRC/SHA/coverage PASS，內清冊SHA839cb624fde3340e81ac71274ec0c60b69d388d3967b1e494ba960d4c4dfe520；外清冊3740 bytes SHA bc7e4cf28a73ea1da3c6b031e2be42df860f85ee1e422b7ae27f6f396446e2de。I33–I36世界依賴、I37/I38歷史證據保留，無DB delta，PENDING_TRANSFER，無需分卷。不刪資料/付費/改main。下一步只續細500→1000ms，50筆待算，再處理獨立host與其他原准入。提示詞VALID。


## 2026-12-16｜M1-I38 中網格完整物理重播通過，細格310ms（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/84703d1829e8af01bda47fbca94ebed0307f3d45/docs/m1_integration_i38_review.md 。本輪核對I33–I36原ZIP及I37 ZIP/修復清冊SHA，fresh restore I34 469/I35 491/I36 516 payload，I37 19 payload exact。開工I37 PENDING_TRANSFER，期間Dots完成VERIFIED_RESTORE；GPT兩附件metadata exact，Dots遠端下載及恢復紀錄已讀，GPT遠端二進位下載NOT_RUN，不重傳I29–I37。原v0.11完整ZIP未取得，參照保存05/78，政策不變。
凍結I36、沿用同I32及I37重播工具，粗102/102不重算，中67→102(650→1000ms) FULL_GENESIS_REPLAY_PASS_LOCAL，細22→33(200→310ms) PARTIAL，共新增46、累計237/306筆完整收據/chain/outbox/checkpoint吻合。I37前綴102/67/22 exact，I36全部516 payload SHA unchanged。17批累計批次292.893658714秒，初並行後因資源競爭改單程序有界續接，非walltime或加速比較；無新物理程式、無新正式啟用。前輪5/5負控制保留，本輪未重跑；三證明budget0及新ZIP解出後再核PASS（無新物理命令）。I36原forward gate6.0447790169429215%/strict shrink true保留，非全factor重播完成。CI/獨立主機NOT_RUN，E017/E018/M0/M1 NOT_ADMITTED、M34 formal/I27 selected29/29、歷史15.7249046% FAIL、E299 BLOCKED保留。
I38 evidence-only ZIP 469752 bytes SHA c4259ee9b99df4ccc67089a3b874724c1917631efa76fe6e6a2c8244e958d4d8，27 payload CRC/SHA/coverage及fresh certificate validation PASS，內清冊SHA1ff1aa032b25cdfe1158a867bb1cd4d4ccd571a41156d0dc820aa9830ddb90b9。外清冊4343 bytes SHA8bda35701d66af54a78a16ea9a77e9c2ec214ae8b5e9fa591514c26e29e9d4e4。I33–I36世界依賴及I37歷史證據保留，不重封DB，PENDING_TRANSFER，無需分卷。未改main/刪資料/付費。下一步只續細310→1000ms，69筆待實際重算；其後獨立host及E017/E018/M0等正式前置，不能自動放行。提示詞VALID。


## 2026-12-16｜M1-I37 同 I32 從 genesis 物理重播及中斷交接修復
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/0059f88b73130aa8429305899d1e3125135f59c0/docs/m1_integration_i37_review.md 。I36 Dots VERIFIED_RESTORE，GPT核對兩遠端附件metadata，前輪本地I33–I36/516 payload/3DB SHA核對；GPT遠端二進位下載NOT_RUN。原v0.11完整ZIP未重新取得，參照保存05/78及既有政策。凍結I36三DB及物理核心。新工具 tools/i37/replay_i37.py、guard_i37.py 從genesis實際重算，逐命令完整收據、chain/outbox/checkpoint及state核對，可信本地原子續接。粗102/102及1000ms FULL_GENESIS_REPLAY_PASS_LOCAL；中67/102及650ms，細22/102及200ms PARTIAL；合191/306，5/5負控制正確拒絕。11批累計批次秒160.17310673，非walltime或加速比較。原1s gate6.0447790169429215%、strict shrink true結構復核，非全物理重播。全factor replay未完、CI/獨立主機NOT_RUN、E017/E018/M0/M1 NOT_ADMITTED，M34 formal/I27 selected29/29及歷史15.7249046% FAIL保留。
I37 evidence-only ZIP 330723 bytes SHA5ba47eaf4bfda10729434d50c66edf79533c9087d1bde20cf285f6c525c137e5，19 payload CRC/SHA及coverage中斷恢復後再次核對PASS；內清冊SHA69a715d447fbe8a6c1b0b437fa4beb979337adca31898c2c9ae4f551961280e7。依賴I33–I36，無新DB delta。外清冊在中斷後原件不可取得，已重建正式交付 M1_I37_dots_manifest.json 3347 bytes SHA104c6855270bf6ffe9f24c2e6b06fc31bfa08cc1bc3d6c23d2f9dbe3d0038424，取代前報告3429 bytes清冊的交付pin，保留歷史。PENDING_TRANSFER，無需分卷。未重跑物理，未改main/刪資料/付費。下一步續中650→1000及細200→1000ms，完成全部本地重播，獨立host及E017/E018/M0等前置。提示詞VALID。


## 2026-12-16｜M1-I36 原始一秒海岸數值收斂門檻通過（非正式准入）
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/797b4c13f48e043f0dda513315ae26be178869e5/docs/m1_integration_i36_review.md 。I33/I34/I35本地ZIP及I35清冊SHA核對，fresh restore I34 469/I35 491 payloads，三DB exact；開工I35 PENDING_TRANSFER，開發期間Dots完成VERIFIED_RESTORE，GPT已核兩遠端附件size/digest exact並讀Dots恢復記錄，GPT獨立遠端二進位下載NOT_RUN，I29–I35不重傳。原v0.11完整ZIP未取得，本輪重讀已保存原05/78，保留原SHA及政策。
同I32細770→1000ms，新增230/累計3000微步，924000 groups、2244 caps、274 changed payments、824 zero packets(0/15/809)，0水固殘差/CFL retry，無新已記錄物理拒絕。兩次運算呼叫逾時，810/990ms已落盤，重開integrity核對後同identity續跑；原I35 journal/outbox102/102/79前綴exact，三DB結構/chain/export/SQLite integrity/FK PASS。全部三解析度1s，1001共同樣本，出口2638.658845511770/3409.793306406027/3629.168523823614kg；原始relative 6.0447790169429215%、strict shrink true，原1s forward numeric gate PASS。原歷史15.7249046% FAIL保留，非完整物理重播/獨立參考，I32 full replay/CI/獨立主機NOT_RUN，M34 formal/I27 selected29/29不變，E017/E018/M0/M1 NOT_ADMITTED、331E/13PLAY NOT_RUN、E299 BLOCKED。無新物理核心/正式啟用/實測加速聲明。
I36 lossless delta 17003398 bytes SHA256 52d510344611d29e2964f40a63735369fbad8e3c55ecad618078c3378963984f；27 payloads，21507 changed fine pages，I33+I34+I35祖先不可刪。fresh restore516 payloads，清冊SHA a7578392cdc52f7c125b7df14726d72aff5d85e81691fe23b40031cbb7d4cfb2，三DB SHA/integrity/FK/prefix PASS，f4 SHA a81627513e993b7d105461aa69a72770f44d48a048c80fa32ffe5bebdc792739。I36清冊2285bytes SHA881b0dcc6820361031ae82eabdc825fffe33d7b44a6f5daf9493ffb6c5c5ead2；單檔<19MB PENDING_TRANSFER，使用者交付Dots。恢復見報告。不刪/不付費/不改main。
下一步凍結三解析度1s候選DB，優先完整從genesis物理重播、原始gate復核及E017/E018/M0等全前置；如重播成本過高，使用可驗證分段且從genesis起算，不以已存state當作獨立重播起點。G1/M268/shared face/reflux/AMR依其他准入要求推進，不因本輪成功或未完成重播而反覆建立新求解器。提示詞VALID，既有30/25/20/15/5/5政策保留。


## 2026-12-16｜M1-I35 同 I32 細格跨越舊758ms拒絕位置
工程報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/e0d7f54bb55033f3d6a67e8320179f104fed4345/docs/m1_integration_i35_review.md 。本輪恢復I33/I34四分卷及兩ZIP SHA exact、469 payload，I34四遠端附件metadata exact，Dots索引VERIFIED_RESTORE，GPT獨立遠端二進位下載NOT_RUN；I29–I34不重傳。原v0.11完整ZIP原始位元組存取受阻，讀取既有私人05/78原文，不冒稱本輪完整ZIP核實。沿用I32，細570→770ms，200新微步、累計2770、762080 donor groups、430 caps、63 changed payments、236 zero packets removed(0/15/221)、0水固殘差/CFL retry/新物理拒絕；已跨758ms。粗中1s原DB不變，journal/outbox102/102/59前綴exact，結構/chain/export/SQLite integrity/FK PASS。共同770ms relative10.380692353182396%、strict shrink true，原始1s NOT_EVALUATED，full physics replay/CI/獨立主機NOT_RUN。M34 formal、I27 selected29/29、原歷史15.7249046% FAIL、E017/E018/M0/M1 NOT_ADMITTED、331E/13PLAY NOT_RUN、E299 BLOCKED保留。
I35 lossless delta 14334694 bytes SHA256 3c5d0929a9f7c78a56a732e630cc56920c07ec6314e1188faa44b1e753fac275，24 payloads，18512 changed fine pages，依賴I33及I34原封存，fresh restore491 payloads，三DB SHA/integrity/FK PASS；f4 SHA8f7850d3453ea36b48f248c573255d526b0927b214bf02f2667fd97ab58f3dca。I35清冊1756 bytes SHA c45f74a0611b7ef3a95d71112bd55e51cdcaaf49a7870be12f2a340f850b5010。單檔<19MB，PENDING_TRANSFER，使用者交付Dots；完整恢復指令見報告。無新物理核心、無實測效能宣稱、不刪資料不付費不改main。長期提示詞及30/25/20/15/5/5已納入兩政策，本輪確認VALID。
下一步同I32只續細格770→1000ms，完整物理reopen/replay及原始10%/strict shrink；不通過則轉G1/M268實際初始化次網格/共同面/reflux/AMR與補丁。


## 2026-12-16｜M1-I34 同I32續驗，中格1s與I33增量備份
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/751e0eaa2e6e3953f6ef78ee216a4b4d9e6740b7/docs/m1_integration_i34_review.md；dev登記 c6b28ba7a96ad00556b132c6d70a32cf5be625d3。I33 4遠端附件size/digest exact，Dots記錄遠端回讀/重組/438 payload及3DB恢復完整性/FK PASS，GPT實核metadata及本地原檔，未獨立遠端下載。I29–I33不重傳。原v0.11 SHA及05/78規格、I33 438 payload CRC/SHA及開啟3DB、389 source/public pins核對，435繼承非DB成員完全不變。七批同I32 identity 1000/690/370→1000/1000/570ms，新510累計2570微步，621280 donor groups、18 caps、8 changed payments、25 zero packets removed(0/15/10)，0水固殘差/CFL retry/新拒絕；fine時間預算停止。原I33 journal/outbox102/71/39前綴exact；全結構、chain/export、SQLite integrity/FK PASS。共同570ms/571樣本出口742.882432915131/1341.040683506992/1667.053921111865kg、relative19.55625030937415%、strict shrink true，原始1s NOT_EVALUATED；不同時間診斷非求解器改善。粗中正向1s，full replay/CI/獨立主機NOT_RUN。原始歷史15.7249046% FAIL、I27 selected29/29、M34 formal baseline不變，E017/E018/M0/M1 NOT_ADMITTED、331E/13PLAY NOT_RUN、E299 BLOCKED。
I34採用可驗證增量，不重複封存已核實I33原檔；tools/i34/i34_delta.py blob dd4c64a567cafb00f2c21ba47abf014b11bcf578，4096byte頁變更0/7156/18070，delta35 payload CRC/SHA。M1_I34_positive_continuation_DELTA.zip 19163316 bytes SHA256 ae1201ed502523033666007492a70f4d94e4857c06f04f936e06c7b95dbf1c0a，唯一祖先 M1_I33_positive_continuation.zip SHA256 73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98。fresh restore469 payload全SHA及3DB exact/SQLite integrity/FK PASS，f1 d6e7c9053a44ce81fe58ec923fd19a5f4d97f0cb5ca6e7ce722f1aea2a91f0ea、f2 3933dd3dceab56fcf5b5946b02d1ea64d61b9055d59186198aa7506ade962fc5、f4 9eba9382a7b2cad23d03d818a7a63c1f2bfbe5d746ac6939df69fe3a89aa2e88。兩卷19000000/163316 bytes SHA1840c177237fb5bccd525e74d63ccd68d7c6b52e388f8601cde270a0f6a9a346 / 3dd26ad1bfe528ae963c98fdf95f3db9525c88c989dbe5e0ad2ea1d2d1b3b87e，原始位元組重組PASS；M1_I34_dots_manifest.json 1950 bytes SHA055596acc74bd064b011235e60ffb2cdba30f4c785dfe3f145c86eb7b7c0f003。PENDING_TRANSFER，使用者交付Dots；保留I33祖先，恢復命令見報告。不宣稱物理加速，不刪資料、不付費、不改main。六方向01及正式驗收證據與備份效率；其他方向未新增整合。
下一步：只續fine570→758→1000ms，粗中不重複正向，完成full reopen及原始10%/strict shrink；若不通過轉G1/M268真實初始地形次網格/共同面/reflux/AMR與補丁整合。提示詞VALID、既有30/25/20/15/5/5浮動政策不變。

## 2026-12-16｜M1-I33 同一 I32 物理核心續驗與自主接續政策
工程報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2c3d9fc50a36556b8af9c657249009ee4223ccb4/docs/m1_integration_i33_review.md；開發登記 b14922b57fa869d28318d45da7b8b8c6e9e6f374。原始v0.11 SHA核實、I32 408 payload CRC/SHA核實，389份source/public不變。I33是工程恢復點，非新求解器。相同I32 identity續跑600/330/140→1000/690/370ms，新增990、累計2060微步，425920 donor groups，0 caps、2 changed payments、10 zero packets removed(0/9/1)，0水固殘差、0 CFL retry、0新物理拒絕。113筆原journal/outbox前綴逐字一致，三DB結構/chain/export/SQLite integrity/FK PASS。稽核首次因合併呼叫逾時，單獨重跑通過。共同370ms/371樣本出口198.846161965621/476.884683451741/766.315877304498kg，relative37.76917618760894%、strict shrink false；原1s gate NOT_EVALUATED，不拿不同時刻比較冒充收斂改善。full replay/CI/獨立主機NOT_RUN。原I30/I31歷史失敗保留，I27 selected29/29、M34 formal baseline不變，E017/E018/M0/M1 NOT_ADMITTED，331E/13PLAY NOT_RUN、E299 BLOCKED。
使用者確認浮動權重次網格30/共同核心25/原始准入20/AMR15/成熟效能5/Dots5，非工時或完成度。政策開發commit3a19498f2ae64418f1feb7e492320cb0ec6258cd、handoff政策15d97e308c7513fe9b061cc853dfc15c07bcf081；每輪明確回報六方向/實際整合/驗收差距/提示詞有效性。原規格及批准制度不變。當前提示詞仍有效。
I32 於本輪開發期間由Dots完成私人Release；GPT已核實兩附件的遠端size/digest exact，Dots索引記錄遠端下載、408 payload、CRC、三DB SHA/SQLite integrity/FK PASS，VERIFIED_RESTORE；GPT未獨立下載或物理重播。I29–I32不重傳。I33獨立完整封存 M1_I33_positive_continuation.zip 34157849 bytes SHA256 73e518fe862a73d7e44e7ed87d5623c0b5889c52c2a0589246841cf0dc01cf98，438 payload CRC/SHA、三DB重新解出SHA與SQLite integrity/FK PASS。兩卷19000000/15157849 bytes SHA abbafaa0594f449292872a49edc0ad3b7d6fa587e77ec3c7d1511b50168cc054 / a95ab85e86045816702d50ea6b758d7a179dd990d7be3b9043da5c295e7cb87a，本地重組PASS；M1_I33_dots_manifest.json 1971 bytes SHA fe672987bd11c89cb5225ca068e347e4687119594c10ddec28680b6943d98e68。待使用者交付Dots，不假稱直接調度。I33無恢復祖先依賴，選獨立封存因開工時I32遠端仍待傳輸；保留原檔及全部歷史。恢復命令見工程報告，使用run/i33_final_audit.json。未刪Library/未付費/未改main。
下一步先同I32身份完成中格690→1000、細格370→758→1000ms，再full replay及原始10%/strict shrink；若不通過實際整合G1/M268初始地形次網格/共同面/reflux。無新增物理程式或加速宣稱，這輪僅六方向01與准入證據。

## 2026-12-16｜M1-I32 正質量封包候選與 GPT × Dots 協同
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/e137e90a24412c0eeea92d92af6df81e999e8fc4/docs/m1_integration_i32_review.md；開發最新531493f366fb0694a88af14e66a18f0fcb720079。保留handoff新增的docs/GPT_DOT_COLLABORATION_POLICY.md及入口連結；開發政策附錄commit556e8ab72cea7459bc4e668a7912f658a5c4b453。GPT開發/封存/分卷/提示詞、使用者交付Dots、Dots私人Release傳輸及恢復，GPT核對；無直接代理橋接。I29–I31遠端8/8附件size/digest由GPT核對，Dots索引記錄遠端下載/合併/CRC/434 payload恢復/三DB/SQLite完整性與FK通過；GPT未獨立下載或物理重播，不重傳。原v0.11 SHA及I30 425 payload CRC/SHA、380 source pins核對。
I32 distinct positive candidate tools/i32/prepare_i32.py，coast1967400cc3177375a32c4e1d5b25ca55a2704c98/durable049bc4b53c9f5f72f9a1d943105e001ef76c109f/transportadd29e6692614934d97bf14db60822f589c2b759。保留原64ng投影檢查、守恆/材料/正質量順序/幾何，僅分別省略active/substrate零整數封包，兩worker入口共用，durable拒絕零封包。4/4 tests incl3000隨機組；唯讀I31 detached750→760ms十步，opening28零、後續16零省略，0水固殘差，原DB不變，不拼接。新同genesis獨立600/330/140ms，1070微步、183040 donor groups、早期0 cap/changed/zero removed、0 CFL retry/水固殘差，time-budget stop無物理拒絕。113命令effects與I30/I31共通前綴一致（排除新計數欄），結構/chain/outbox/export核對，非full replay。common140ms relative63.91286425247933% strict shrink false，不與I31 750ms直接比較。原始1s NOT_EVALUATED。
I32 standalone ZIP M1_I32_positive_packet_candidate.zip 13486904 bytes SHA256 c179161c1635444429aa1b0eb546eb0c8ec316cfe47c4e8283679c94781df11a；408 payload SHA/CRC及3 fresh extracted DB exact。f1 c5a7e600a15a2088bcb170b14efd36143de64346c4604ed90c823e6275a0017e，f2 8dbae3f38f30afb9a118f794538e62d060e15dabfba79deb816ba7da3721f6e4，f4 c4475726449a236bcac0c9c8a261d0e7d8923290b8c44e0cc3a5f589771c7fce。M1_I32_dots_manifest.json 1329 bytes SHA0564e029f2ef7848baf5044773fec8c957c6efdaa0d3aa99a37ff45e76d188e5，單檔<20MB，PENDING_TRANSFER；已登私有索引。通用tools/i32/make_dots_manifest.py 19MB上限，實際單檔及synthetic兩卷重組PASS。使用者交付ZIP/清冊/提示詞給Dots，恢復指令見報告。無增量祖先依賴，舊I30/I31歷史保留。
下一步同I32 identity由各自終點續驗至1s，細140→758→1000，full reopen與原始10%/strict shrink；未通過則G1/M268實際初始地形次網格/共同face/reflux及補丁整合。I27最新remote selected29/29、M34 formal latest_verified不變、E017/E018/M0/M1 NOT_ADMITTED、331E/13PLAY NOT_RUN、E299 BLOCKED。獨立主機/CI/full I32 replay NOT_RUN。無物理效能宣稱、main/force/付費/刪除。


## 長期開發與備份分工（2026-12-16 起）
每輪先依 [GPT × Dots 協同開發與備份指引](docs/GPT_DOT_COLLABORATION_POLICY.md) 核對工程與前輪備份，保留原始驗收和歷史證據。早期的待傳輸記錄描述當時狀態；最新私有備份狀態只查私人索引，不重複上傳。


## 2026-12-16｜M1-I31 同I30續驗、零床層封包拒絕與私有增量備份
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/783db0acee2906b9bb51cdad33720c7ce8aad02f/docs/m1_integration_i31_review.md；開發最新 ce10d804faac55cc357636e576674ad3746c1ee3（patch register）。已讀三交接及私人README/index/inventory，核實private/push；原v0.11與I29/I30 ZIP SHA256、I30 425 payloads/3DB核對。使用者新政策I29起大型資產私庫強制備份已附於 docs/MATURE_NUMERICAL_ARCHITECTURE_POLICY.md commit 3c83a40134ae256acaca8cc02e2e9ca8f13baed1，保留原六方向、10%/strict shrink及30/25/20/15/10權重，開發備份並行。
I30同identity、380 exactcap source逐字不變；fine620→750ms 130新接受微步，13命令，原journal/outbox前綴64/77一致，粗中102/102不變。原子750→760ms command拒絕split，原head不變。粗中細1000/1000/750ms，2750步/748000 donor groups/362 cap/53 changed payments、0水固殘差/0 CFL retry；共同750ms/751樣本出口1456.460624357035/2223.727354751436/2497.920573481788kg，relative10.976858977872184%、strict shrink true，1s gate NOT_EVALUATED。中格完整同主機物理fresh reopen PASS213.3588522099999s，state/chain一致；粗格I30 PASS保留。細格full replay、獨立主機/CI NOT_RUN。
唯讀診斷工具 tools/i31/diagnose_split.py：750→758ms detached8步，758ms worker split x=0 m=0 packet=[0,[0]] cell390 r19c10，opening全域28零質量封包。僅在worker輸入省略全零A/B封包後758→760ms兩步均通過原verify，移除28/2零項，max projection2.2109375/1.88818359375ng，原DB不變，候選未啟用、不得拼接。下一輪source-pinned權威整數封包零質量規範化與所有worker ingress相容，保存非零材料/次序/幾何/水固/carrier，正負控制，從相同genesis獨立驗證；不要放寬split或重複無效donor研究。若1s仍不收斂優先G1/M268真實初始化地形次網格/共同面/reflux及既有補丁。
I31私人增量 M1_I31_coast_continuation_DELTA.zip 9510897bytes SHA256 73bc8fa1039e9bcbd68ea8cb5d29488defb6475e31c59439c05e46c39b710f70，13 payloads SHA/CRC，依賴I30 ZIP SHA a53487dce02c4e3da541b75f9ef755ebb6bbb1f195a07621b517404f8e58792f；0/0/12150 changed 4096byte pages，fresh restore 434 payloads及3DB逐字一致。f4 SHA fdc7c87b9e9c315e224c4b98378fb3a1d02b7d29a1f7fd18867353f4c2cc32f2，恢復指令見報告/ tools/i31/i31_delta.py。I29/I30/I31均本地下載原檔、PENDING_TRANSFER，不可刪。私人庫新增5份v0.11精確成員，共7份verified，不是完整ZIP。私人owner-run Release工具已保存並讀回，本地I29/30驗證器通過，未實跑remote transport；無binary path bridge/Release工具，local DNS不可用、無gh。使用者可透過私有Release或已授權CLI傳輸。私有索引已核對，公開不刊私人位置，不刪Library/不付費。
I27最新遠端selected29/29、M34 formal latest_verified不變，歷史15.7249046% FAIL、E017/E018/M0/M1 NOT_ADMITTED、331E/13PLAY NOT_RUN、E299 BLOCKED。未修改main或強推，未宣稱新效能或正式准入。


## 2026-12-16｜M1-I30 精確供體限流、原始獨立海岸續驗與雙倉庫並行
報告 https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b17caaf97b1684175328249a0b17b4de65e82f53/docs/m1_integration_i30_review.md ，開發分支最新 e3bf184b78839e49a4a885f7663b61c742379733（patch register）。使用者確認新長期政策已附於 docs/MATURE_NUMERICAL_ARCHITECTURE_POLICY.md，保留舊六方向/原始v0.11/OPT，浮動權重共同整合30、次網格成熟25、原始准入20、守恆效能15、私人遷移10（非工時）。原v0.11 ZIP實核SHA256，讀05/78；I29 archive/427 payloads及三原DB核對。
I30 distinct exactcap candidate，tools/i30/prepare_i30.py 重用原生水力/packet/dry/pore/momentum及I28集中投影，權威由原始dyadic kg demand和opening整數庫存精確比例限流，不放寬stock。獨立逐步重算worker binary64 paid，嚴格相等，1/4ng每筆相容預算僅比較未取整差，非超支容差。I29原560→570ms detached診斷10步、7040 groups、10 cap、0水固殘差，原DB不變。I30從同初始獨立運行1000/1000/620ms，2620微步、656480 groups、68 cap、15 changed payments、零水固殘差/零CFL retry，細格已過564ms，無新物理拒絕，時間預算停止。共同620ms/621樣本出口928.176557327100/1583.715265729485/1896.732396342151kg，16.50296748325276% strict shrink true；原1s三因子NOT_EVALUATED。粗格完整同主機fresh physical reopen PASS63.060325256s，chain/state一致；中細full replay、獨立主機/CI NOT_RUN。全三DB結構/chain/outbox/出口核對PASS。未啟用共同生產核心。
4/4 local tests（3000窮舉oracle等），首次負控制3/4 FAIL因案例未超budget，修測試輸入不改solver，留存。fast_cap optional整數特化17040組（7040真實/10000合成）逐值等價，5/5配對較快median ratio .2846266667448098，並行CPU負載下輔助函式、NOT_ADOPTED，非正式OPT或全引擎。
私人備份：已將原始v0.11 ZIP中05/78兩份規格原文遷移至已核實私人vault（遠端blob及內容一致），完整v0.11/I29/I30 ZIP仍PENDING_TRANSFER；不刪Library。I30完整可恢復 M1_I30_exact_cap_candidate.zip 56240149bytes SHA256 a53487dce02c4e3da541b75f9ef755ebb6bbb1f195a07621b517404f8e58792f，425 payloads 全CRC/SHA、三DB fresh extraction exact，conversation download only；私有index已回讀。恢復命令/DB pins見報告。大檔傳輸阻礙仍在，未稱遠端原檔成功。I29 archive與原歷史保留。公開不揭露私人位置。
下一步：優先I30 fine620→1000ms同一identity續跑，完成中細replay及原始gate，若不收斂立即真實初始化地形G1/M268 subgrid/reflux/共同核心整合。原M34 formal latest_verified/I27 29/29 remote selected均不變，歷史15.7249046% FAIL保留，10%/strict shrink不降、E017/E018/M0/M1 NOT_ADMITTED、331E/13PLAY NOT_RUN、E299 BLOCKED。不改main/force/付費，不捏造完成率。


## 2026-12-16｜私人備份遷移與保留政策（I29 後）
使用者已指定獨立私人 GitHub 備份倉庫，已核實 private、pull/push 並完成 README、BACKUP_INDEX.json、Library metadata inventory 遠端回讀。私人位置由使用者保留，不在公開工程中刊載私人路徑或資料。公開倉庫繼續保存合法可公開程式、研究、交接；私人倉庫保存原封存、DB、證據及授權許可的私人資料；Library 只在完整遷移驗證後成為近期工作快取。
I29 52121867 bytes ZIP SHA256 d3e30ff261077334c94d4b8d410fba73d9529a8d01a66317dcb43827960294fd 本輪再次實核及 ZIP CRC PASS。私人 vault index 已記錄，但二進位原檔仍 PENDING_TRANSFER：連線可寫文字/Git blob、無直接容器檔路徑傳輸，原生 GitHub DNS 失敗。建議以授權瀏覽器/CLI 私人 Release 附件上傳，先查私人可見性，核對遠端 SHA256、大小、下載及恢復後再更新狀態。已盤點 Library 771 份（metadata only；未表示全部原檔可用或已備份）。不刪任何 Library 資產，不清理原始 v0.11/M34、I28 增量祖先或 I29 唯一副本。保留各歷史及 M1 正式門檻；工程接續點仍 I29，未新增物理驗收。


## 2026-12-16｜M1-I29 原生海岸集中支付接入（獨立候選，原始驗收未通過）
工程報告：https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/e7311b39eaf917cbf2667267ec27d065431dbf79/docs/m1_integration_i29_review.md
開發分支 dev/m1-integration 提交 e7311b39eaf917cbf2667267ec27d065431dbf79；I27 29/29 仍是最新遠端核實候選。原 v0.11/I28 archive/3DB/377 coast source pins 核對。I29 distinct candidate (tools/i29/prepare.py, new identity) 直接重用原生水力、床層、孔隙、侵蝕/床載/懸浮、外部動量及耐久帳本，只集中 E/B 與 D/T 原始支付，嚴格精確 raw ng aggregate cap，原水量檢查保留，未啟用於原版本。Detached 原550→560ms 十微步全過，557/558ms 各修正1ng，原DB不變。
從全新相同物理初始條件獨立運行，初次工具逾時後同 I29 新DB續跑：粗/中/細1000/610/560ms，2170接受微步、0水固殘差、0 CFL retry，原71/58/57事件物理收據一致（僅移除新增診斷欄），細格實際兩筆修正。共同560ms出口707.286539723712/1293.26950752469/1621.291219902235kg，20.232127846675503% strict shrink true；原始1s三因子NOT_EVALUATED。新細格560→570ms在564ms拒絕：r5c5活動庫9706252768ng，raw aggregate超59/33554432ng (~1.758337e-6ng)，rounded sum等庫存；精確需求比例cap參考與worker最大差1.4952264e-6ng。保留原始I28整數超支與I29 raw拒絕，原候選/DB不改，失敗窗口原子不變。新候選下輪應從原始相同genesis獨立採用精確有界需求分配，記錄worker差異與事前誤差預算，非放寬I29。完整物理fresh reopen及CI尚未執行。
選用候選fast_donor.py common binary64 denominator整數特化，10005 cases/3346 rejects逐項一致，五配對5/5較快，median ratio .3437409843574858，只輔助函式、NOT_ADOPTED/非全引擎。B NOT_RUN、D保留I27。次網格/G1/M268、reflux及dry-capable D待續。
重要恢復阻礙：完整私人 M1_I29_strict_donor_candidate.zip (52121867 bytes, SHA256 d3e30ff261077334c94d4b8d410fba73d9529a8d01a66317dcb43827960294fd, 427 payloads, 3DB fresh extraction byte-identical) 已生成但 Library 達儲存上限，拒絕上傳，LOCAL_DOWNLOAD_ONLY。使用者需保留本輪提供的ZIP或提供合法私人備份空間；本GitHub只保存程式、公開工程摘要，不包含DB。恢復命令與DB pins見I29報告。若ZIP不可取得，從原I28私有封存與I29程式重新運算，不宣稱I29完整DB已遠端保存。
正式M34/latest_verified、原I28軌跡690/560/550及replay440/240/270、原始1s 15.7249046% FAIL、10%/strict shrink、E017/E018及M0/M1 NOT_ADMITTED不變。無main/force/paid compute，不刪舊資料。


## 2026-12-16｜M1-I28 原始海岸續跑、供體量化拒絕與候選修正（LOCAL BOUNDED）
工程報告：https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/f69aa36124b08e1b95b1a7bd4830955708cfcd1e/docs/m1_integration_i28_review.md
開發分支 dev/m1-integration 提交 f69aa36124b08e1b95b1a7bd4830955708cfcd1e，I27 遠端 29/29 仍為最新遠端驗證基準，不以 I28 取代。原始 v0.11 SHA256 核對；21 私有封存、337 payload、377 coast source pins 恢復。原 v6 粗/中/細 690/560/550ms；新增 30 接受微步，零水固殘差/零 CFL retry。細格 550→560ms 拒絕，557ms r5c5 活動層原庫 9663982542ng、獨立取整侵蝕/床載總 9663982543ng，超 1ng；原始 authority 不變，保留失敗。公共 550ms 551 samples，20.931171177496016% 差距、strict shrink true；不是正式 1s 收斂。細重播 250→270ms，前綴 440/240/270ms，同求解器。候選 tools/i28/m1_donor_projection_candidate.py，5 local tests PASS 含 10000 窮舉參考比較；未啟用、未經共同核心/CI/原始同初始驗收。無新效能宣稱。
私人 Library /引擎/M1_I28_coast_continuation_DELTA.zip（1614368 bytes；SHA256 dd371a9ef7042329fe3f17d608b99203d922ae9ba28a698930e8b79384f9abb4；I27/final base），0/521/1119 changed blocks，28 restored payloads；三 DB fresh restore byte-identical、Library readback cmp。恢復命令見工程報告，私人資料不公開。
下一步：優先供體集中量化與共同 receipt/packet/carrier/momentum/床層核對，保持原始失敗不可改寫；新求解器必須由相同 genesis 獨立演化，不拼接不同物理歷史。次網格 G1/M268、reflux、C1 時間面餘數、D dry-capable、B 精確後端待續；不降 10%/strict shrink，不捏造地形。原始歷史 15.7249046% FAIL、1s NOT_EVALUATED，E017/E018、M0/M1 NOT_ADMITTED，M34 formal latest_verified 不變。全共同核心本地未恢復，原始海岸來源及 DB 已恢復；不改 main/force/付費算力。


## I27 最終 CI 回讀（取代下方 IN_PROGRESS 狀態）
最新工程報告 bd32d36fa6e937ab723fc8333c08f3557910cc19，實測 checkout 87cc1890be03c53bd06e0a7e2b471d21cf0410ce。[CI 49730749835](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49730749835) 完成 SUCCESS，29/29 selected jobs SUCCESS。historic exact job153196028335 第三事件144.705241371s，full oracle57.423495467s，fresh reopen完成，head同7cd55651789e17a2c5dcd069f02e6deae7b038721131789a9ac8a44bac9521e6。兩次360s extended歷史驗證通過；不冒稱算術加速、不覆寫原240s逾時或首次NumPy dependency失敗。最新selected全綠回滾為87cc1890be03c53bd06e0a7e2b471d21cf0410ce，I23舊全綠保留。原始1s海岸NOT_EVALUATED、M0/M1 NOT_ADMITTED。I28維持次網格實際整合優先。


## 2026-12-16｜M1-I27 成熟 Clawpack D 參考、A/C1 直接對照、原始海岸續驗
最新核實範圍 [ecfce2bf7c6e](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ecfce2bf7c6e498dc63d319abbfde170df62f979)，實測checkout 87cc1890be03c53bd06e0a7e2b471d21cf0410ce，I26回滾 f8f24ac53e8d8b53e87eec28ec9044c42c69a1bc；I23全綠回滾58713f6fb17aa0ebee3592fc429ae8dece60974d。原v0.11實核ZIP SHA256 2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99，05/78 M1及OPT、MATURE_NUMERICAL_ARCHITECTURE_POLICY與30/25/20/15/10保持。詳見docs/m1_integration_i27_protocol.md、docs/m1_integration_i27_review.md。
D首次實際重用外部求解器：本地下載失敗，遠端取得Clawpack5.14.0 PyPI archive SHA256 b9f3208fe9e1d834122ae86e2af536a3010435d0d65e6629f360416ea9cffe89，root/riemann LICENSE SHA256 668317944192d8217d63c0fd0730f889bd07f759b69ed6b657e1fb9902145ebe，BSD notice核實，原版shallow_1D_py.py SHA256 e49b57ac99af993b6aec3ae734d8d675fdfe1437fa631e38daf2bce4b89c741c。獨立reference adapter src/m1_clawpack_reference.py，不載入權威世界；無外部源碼再散布、未執行setup、非完整GeoClaw/乾濕/2D/AMR/泥沙。NumPy2.2.6 CI不相容，首run49730545994 28/29 SUCCESS、maturehydro job153195360480 dependency FAIL，保留；只改pin2.3.5後run49730749835 maturehydro job153196028266 SUCCESS。完全全濕1D反射[-4,4]m、g9.81、.2s、40/80/160格同20/40/80 steps；非平床靜水平衡兩法mass residual0、combined component max current5.862e-15/D2.950e-15。濕潰壩解析cell averages128 midpoint，h L1 current[.0286914933,.0199325562,.0136423063] vs D[.0264906529,.0175547606,.0118923416]m，q L1 current[.1113051606,.0745301472,.0514451999] vs D[.0984812482,.0643655716,.0445740081]m2/s，皆strict shrink及預登記門檻PASS，最細D低12.83/13.36%，非原M1或普遍物理可信度。B NOT_RUN，D獨立全濕reference已實測，乾濕及正式整合仍NOT_RUN。
直接A/C1兩次job153195360367及153196028109 SUCCESS，相同genesis、3窗1.5ms/6微步1 refine、同71格support；A head5670b09f0ba0dc8c591646fd36d861e125f91031b3e1802be57fccfd943b1f79、C1 head be7aedeadbd8d8295449767e05165ab56be0d26c2bca71ee40ad04acf096bfb3，兩次誤差逐值一致。C1 max61bits、619 face/231 source cuts、return[61,33,241]Q，reserve[1.2525e-10,1.64e-10,1.265e-10]SI，accounted水含雨/固/碳逐步精確。各local/pool差<=預登記1e-7各SI，最大susp1.2416392435141568e-8kg、bed8.96253295022406e-9kg；非觀測/M1驗收。A→C1同工作調度29.066828521→2.085499952s及24.099211516→1.746213815s (13.94/13.80x)，兩組非OPT正式統計，fresh reopen兩模式都完整，DB14798848→1249280bytes。無20窗A直接或長期準確宣稱。
Historic exact：原240s逾時全留存；明確延長獨立歷史資格測試360s (job cap8min)，原物理/驗收不變，首run job153195360238 SUCCESS、第三head7cd55651789e17a2c5dcd069f02e6deae7b038721131789a9ac8a44bac9521e6、accepted third101.969565038s/full oracle40.118565211s/fresh full reopen complete，非加速宣稱。最新run49730749835在本次讀回28/29 SUCCESS、historical job153196028335尚IN_PROGRESS；不要稱整run全綠，下一次核對最終結論。VERIFIED_REMOTE_SELECTED_I27_PINNED_WET_D_DIRECT_AC1_EXTENDED_HISTORIC_AND_COAST_BOUNDED（historic pass來自首run相同physics checkout）。
原海岸：I26已恢復私有base，實核archive/三DB pin及377 source SHA/Git blob/source_pins，未重建全部祖先包；原v6中細520→540ms、各2原10ms命令，40新微步零ng水固殘差/零CFL重試，journal/outbox前序逐字保留、結構/鏈/出口核實。共540ms/541樣本出口637.908701315792/1198.628644664762/1529.921454194572kg，短端21.654236472173619% strict shrink true，1s NOT_EVALUATED。細重播固定I18目標及I26證書核實後230→250ms、20新微步，cert SHA25673db93193e88ae590ff3d311efc8fe345d164c4a8b0dd7345792259a77dcd8f5；前綴440/240/250ms，同求解器suffix非獨立主機。私人Library /引擎/M1_I27_coast_continuation_DELTA.zip 2234946bytes SHA2569669afd8a32dd45ced9759f4454a2adf492bbac18723c26a56a7a39b5c713a25，I26/final base，0/517/2010 blocks，17 payloads fresh restore三DB逐字、Library回讀cmp一致；恢復命令/pins見docs/m1_integration_i27_review.md與tools/m1_coast_i27_delta.py。原690/540/540ms；歷史15.7249046% FAIL、原10%/strict shrink、E017/E018 NOT_ADMITTED、M34正式latest_verified/main/runtime/CSV不變，M1 NOT_ADMITTED。
I28優先實際次網格重用：已查shore_subgrid_candidate精確四三角storage、g1_storage_candidate stage inversion/edge_depth、M268 pressure bridge（單側向平衡stage）、connected subgrid/fill-spill（獨立head但reduced flow），建立實際初始化幾何的共同storage/aperture、保留不連通水體及載體庫存、同初始coarse/fine與共同face/AMR耦合，避免重做isolated demo。D下一個需真正dry-capable pinned GeoClaw並適配，不把f-wave乾濕外推；C1時間面signed residual及donor/topology safety仍待，原海岸1s與重播續驗；B視瓶頸。原始規格及所有失敗保留。


## 2026-12-16｜M1-I26 C1 共同守恆支付、局部餘數回饋與原始海岸續驗
最新核實範圍 [f8f24ac53e8d](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/f8f24ac53e8d8b53e87eec28ec9044c42c69a1bc)，實測checkout af218dbc2e91ca76a63feb6a83e1be2fc5a850b3，I25回滾 c4b578cdef9ca1655ea1ce38157612d662f3314e；I23全綠回滾58713f6fb17aa0ebee3592fc429ae8dece60974d。原v0.11 ZIP SHA256實核 2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99，05/78與MATURE_NUMERICAL_ARCHITECTURE_POLICY及30/25/20/15/10權重保持。C1 opt-in precision_c1=True需C0和FC/WP床載；同一有向面water向零量化Q1e-12 m3，兩側同值，sediment仍exact donor ratio，momentum原值，carbon仍exact；worker coordinator單一面支付後分發。床載/侵蝕在opening active aggregate cap後向下量化，濕沉積量化/乾格完整結算；raw-minus-paid收據留存，未付需求仍在物理供體，非reserve。局部回饋只用C0實際移除surface water/suspension/四carbon carrier的SUB1e-18整數credit，整Q返還同一網格/載體，濕格/容量允許、排除閉合sea，不新造濕格、不返bed mineral/pore water、不跨格，AMR消失ID retire而reserve留存。精確accounted物理+reserve水含雨/固/碳，原donor/CFL/partition/audit及impulse cap保留。尚非完整fixed FV、未做跨窗口face/source餘數回饋/動量/孔隙/碳量化支付或完整異質AMR，量化可能偏差。
[CI49729019959](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49729019959) 完成FAILURE，26/27 SUCCESS，historic exact job153190396532同第三head7cd55651789e17a2c5dcd069f02e6deae7b038721131789a9ac8a44bac9521e6，144.693430102s，full oracle57.419316658s成功，fresh reopen仍exit124/總240s。保留歷史失敗，非物理assert fail。C1 compare job153190396502 SUCCESS，C0/C1同genesis、20窗40微步10ms、1真refine同71格，C0 head a9c41d947a6f23c6ec1fdcd3b70580a43872e76d935daa91e6cae306f9bfba4e重現，C1 head dfddc24aec60a1cb671a7e2615b9ee1ea8b75c9ffcb320aa1e78826039e2abc3。4937水面/2056固體源非零correction，返還[731,535,2343] Q，C0 reserve[1.30025e-9,2.419e-9,2.5875e-9]→C1[6.4425e-10,9.59e-10,2.475e-10]各SI（水/固/碳，少50.45/60.36/90.43%），max61bits；同工作21.8627455→17.998349838s(少17.68%，一配對非統計)，fresh replay6.044023827→4.504875226s同各自body，DB16396288→9822208bytes。局部/池各SI差全部<=事前1e-7，bed4.2676e-8kg、susp3.9613e-8kg，僅C0/C1非物理真值或原M1。C1 worker job153190396494 SUCCESS factor2 139→146格，4窗/2ms+1 refine，真三spawn vs serial全6 DB rows逐字相同，head ab43526039d9f46654fe697f0a129623c532c5ee00e080ff8492491fab7eabad，fresh reopen同、max59bits；serial3.767760869s vs worker5.137569067s較慢，不冒認加速。拒絕非法manifest/face/credit通過。VERIFIED_REMOTE_SELECTED_I26_C1_PAYMENTS_LOCAL_FEEDBACK_WORKERS_AND_COAST_BOUNDED。B/D NOT_RUN：查Clawpack f-wave 1D variable bed原始碼公開頁警告dry未測，外部repo connector denied，指定tag/license頁不可取得，本地未裝clawpack且DNS失敗；無外部程式移植/授權認證。I27優先真正成熟D pinned來源/授權/獨立水力與原始收斂，先全濕靜平衡/解析再dry solver；C1直接A短對照、帶符號時間面差額與subgrid/reflux等，不重複20窗；歷史exact長驗收分段獨立預算，不重寫失敗。
原始v6海岸：重用I25已恢復DB，實核I25 ZIP及三DB pin、377 source SHA/Git blob與source_pins，未重建全部歷史包。中/細510→520ms，20新微步、零ng水固殘差/零CFL重試，journal/outbox前序逐字保留、結構與出口核實。共520ms/521樣本出口571.387022659576/1105.296129459334/1438.715174354671kg，短端23.17477780443169% strict shrink true，1s NOT_EVALUATED。細重播固定I18目標DB及I25證書核實後220→230ms、10新微步，證書SHA256 2307e9c70ed456279008e1288b82ca89a6a7304eda0f65149e18dea2c624290c；前綴440/240/230ms，同求解器suffix非獨立主機。私人Library /引擎/M1_I26_coast_continuation_DELTA.zip 1366855bytes SHA256 9fb6da2e9f3072386eb6ebc9734a859ab9ac8918561f4b06550975b613be8e4d，I25/final base，0/291/1101 blocks，17 payloads fresh restore三DB逐字、Library回讀cmp一致；恢復命令/pins見docs/m1_integration_i26_review.md與tools/m1_coast_i26_delta.py。原690/520/520ms，歷史15.7249046% FAIL、原10%/strict shrink、E017/E018 NOT_ADMITTED、M34正式latest_verified/main/runtime/CSV不變，M1 NOT_ADMITTED。


## 2026-12-16｜M1-I25 成熟數值架構改革、C0 有界同步庫存候選與原始海岸續驗
最新核實範圍紀錄 [c4b578cdef9c](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c4b578cdef9ca1655ea1ce38157612d662f3314e)，實測 checkout 4d9ca5e2688babfc43f687eeadb4e4b35cfd6e7a，I24回滾 5a3b49519134d739c82ddbf4b496f07bb3a39aca，I23完整綠色回滾58713f6fb17aa0ebee3592fc429ae8dece60974d。原v0.11 ZIP實際SHA256 2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99匹配。使用者確認新永久指引 docs/MATURE_NUMERICAL_ARCHITECTURE_POLICY.md：固定精度FV、成熟水力、次網格、AMR/reflux、multirate、編譯平行；三層數值/唯一權威/獨立驗證；A Fraction/B GMP/C 固定精度/D 成熟外部；浮動30/25/20/15/10成熟重用/高效守恆/原始准入/整合/空間與證據，不是工時，保留原規格與門檻。Clawpack/GeoClaw、AMReX官方方法及BSD、HEC-RAS次網格與Landlab SPACE適用域已讀，未移植或安裝第三方；B/D NOT_RUN。
C0 opt-in manifest bounded_precision=True，窗口內原Fraction精確通量/物理及稽核不變，同步閉合後物理庫存向下量化1e-12各SI，signed momentum向零，重建有序床層與孔容量，限制carrier、速度/乾格；每格delta、池delta、raw pin、raw closing與數值reserve帳本，不跨格移轉。reserve非可用物理庫存，尚無餘數回饋，有向下偏差風險，mass reserve與累計絕對impulse各1e-5 SI cap超限拒絕。exact accounted物理+reserve水/固/碳守恆（雨外源），非物理庫存本身完全無損。C0僅第一階段，非完整fixed-point FV、編譯核心或成熟solver移植，須後續量化面/源支付與局部餘數回饋。
[CI49727618132](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49727618132) 24/25 SUCCESS、整run FAILURE；historic exact job153185822915第三事件head7cd55651789e17a2c5dcd069f02e6deae7b038721131789a9ac8a44bac9521e6通過，145.077s、full oracle57.723s，240s總限fresh reopen仍exit124，保留失敗。新compare job153185823525 SUCCESS，物理genesis pin492829969f497a93a5ac658bd1d45dfdcf30e5f216596d9e57fcc87d0b074307相同，3窗口1.5ms、同71格support及1 refine。A23.326300425→C0 1.746204321秒，13.358x、92.514%少，一配對含調度/驗證不含額外fresh replay，非統計或全球預測；fresh C0 replay .598482221s。A/C0 receipt最大6732950→798494bytes，DB14798848→1937408bytes，碳位元A610/7455/73800 vs C0 46/45/46。床/碳/高程/孔水/池等實際最大差全部<=事前1e-7各SI，非原始M1收斂或觀測驗收。C0 head eb73001052a910977d1c571173b665a8ab7b0f7983008ee91514f5299de419c4。新long job153185822987 SUCCESS，20窗口/40微步10ms、1真remap，15.874962301s，fresh replay4.425548282s相同head a9c41d947a6f23c6ec1fdcd3b70580a43872e76d935daa91e6cae306f9bfba4e。每步committed物理陣列<=128bits，最後carbon45/stocks44/static61/pool47，max receipt811574bytes，DB16396288；reserve water1.30025e-9m3/solid2.419e-9kg/carbon2.5875e-9kg，各步accounted精確與cap通過。無20窗A計時對照、長時物理準確、C0平行、完整fixed FV、編譯/GPU宣稱。VERIFIED_REMOTE_SELECTED_I25_BOUNDED_SYNC_STOCK_AND_ORIGINAL_COAST_BOUNDED。
私人復原377來源及17資料包270payload+I24增量16payload，全部固定雜湊相符。原始未改v6中/細500→510ms、20新微步零ng水固殘差/零CFL重試，journal/outbox前序逐字保留、結構/鏈/出口核實。共510ms/511樣本，出口539.401370694789/1059.185852296651/1393.165523666635kg，短端23.97272008935391% strict shrink true，1s NOT_EVALUATED。細重播固定I18目標DB與I24證書核實後210→220ms、10新微步，證書SHA256 9cf43d11a37e6587ccb4365ff073e004766b76753b6a87a10ebd4cc8f92ab814；前綴440/240/220ms，同求解器suffix非獨立主機。私人Library /引擎/M1_I25_coast_continuation_DELTA.zip 1344766bytes SHA256 253db8d240d03399affc1cdbd4431d97797b8f2faad191f77a2a65d90a353d3d，I24/final base，0/291/1096 changed blocks，17 payloads fresh restore三DB逐字，Library回讀cmp一致；恢復命令/pins見 docs/m1_integration_i25_review.md、tools/m1_coast_i25_delta.py。原690/510/510ms，歷史15.7249046% FAIL、原10%/strict shrink、E017/E018 NOT_ADMITTED、M34正式latest_verified/main/runtime/CSV不變，M1 NOT_ADMITTED。
I26優先C1真正有界面/源支付及容量安全局部餘數回饋，降低C0偏差、維持精確accounted與非負；對照A/解析及成熟D獨立水力參考，先GeoClaw版本授權/乾濕/靜水平衡適配；C0跨尺度與不同時間及worker/拒絕/恢復。續原海岸1s及重播，真次網格/reflux、global frame及M0證據；B視瓶頸，不盲目重寫。保留原歷史逾時，不重複無意義測試。


## 2026-12-16｜M1-I24 長窗口、空間擴大與原始海岸恢復（部分核實，保留逾時）
最新範圍紀錄 [5a3b49519134](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/5a3b49519134d739c82ddbf4b496f07bb3a39aca)，實測checkout cfb4ea3ad54e8dc7ef820ca88a90f1247bf915de，完整CI綠色回滾I23 58713f6fb17aa0ebee3592fc429ae8dece60974d；[CI49714473079](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49714473079) 22/23 SUCCESS、整run FAILURE（歷史三窗口job153142750617 exit124）。完整forcing job153142750543 SUCCESS，64→71格、3窗口6微步1.5ms、1真refine、完整oracle11.559s及fresh reopen全重播通過，head5670b09f0ba0dc8c591646fd36d861e125f91031b3e1802be57fccfd943b1f79；factor2 scale job153142751059 SUCCESS，139→146格、2窗口1ms、1真remap、完整oracle及fresh reopen通過，head621571181eda83826a6fce389d604d88aa47c47ab6a7df9ca1cdf83f0944bf3f。歷史I20相同步長及fixture已真正提交第3窗口（145.322s含事件驗證），head7cd55651789e17a2c5dcd069f02e6deae7b038721131789a9ac8a44bac9521e6、完整oracle57.683s通過、再開啟重播在240s總預算未完成，不冒認歷史模式或全CI通過。VERIFIED_REMOTE_SELECTED_I24_FORCING_LONG_SCALE_AND_ORIGINAL_COAST_BOUNDED。重用同一已稽核sided log、typed carbon避免wire重解，保留完整獨立audit與wire oracle，精度不變。5配對各模式全一致5/5較快，第一窗口historic127.524→107.319ms（15.84%少）、forcing139.256→109.843ms（21.12%少）、scale194.640→150.956ms（22.44%少），非整體長窗加速。forcing carbon最大位元610→7455→73800，static581→3381→33383，stocks592→3823→37206，receipt217435→927474→6732950bytes；historic carbon920→8956→96163，receipt第三15689826bytes，分數膨脹仍未解決。
私人恢復突破：18封存outer SHA與遠端START_HERE一致，17資料/evidence封存270 payloads依固定頁delta恢復、377來源SHA256/Git blob及原source_pins核實，I20三DB逐字吻合、quick_check/FK通過，Node22.16.0/Python3.13.5。中/細490→500ms原v6、20新微步、零ng水固殘差、零CFL重試，前序journal/outbox逐字保留、完整結構檢查及出口重建。共500ms/501樣本出口508.398716149529/1013.498389382834/1347.654983910219kg，短端相對24.795411178447924% strict shrink true，非1s驗收。原I18固定DB及I20證書trace核實後細重播200→210ms，10新微步，證書SHA256 302122cd0c1f3b54aab8ab1c53ad2fc1ab2a4d47b3fa285eb76841ac951bfeb5；重播前綴440/240/210ms，同求解器suffix非獨立主機。新私人Library 引擎/M1_I24_coast_continuation_DELTA.zip 1321507bytes SHA256 db021827880d4dfcdfa831b8322cc553015a32047fc5a1e016c6f7de4053fba3，I20/final base，0/289/1088變更blocks，16 payloads fresh restore三DB逐字、Library回讀cmp一致。恢復命令、DB pins見docs/m1_integration_i24_candidate.md及tools/m1_coast_i24_delta.py。無私人DB公開。I25優先分數算術各階段成本與可選精確加速backend完整receipt對照，分階段長窗/重開驗收不改寫240s失敗，續原始1s與重播。原690/500/500ms、1s NOT_EVALUATED，歷史15.7249046% FAIL、10%/strict shrink、M34正式LATEST/main/runtime/CSV、E017/E018 NOT_ADMITTED不變，M1 NOT_ADMITTED。


## 2026-12-16｜M1-I23 原生降雨/連通海域重置及可信前綴重播（有界核實）
最新核實紀錄 [58713f6fb17a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/58713f6fb17aa0ebee3592fc429ae8dece60974d)，實測checkout be27129fc1bb42265853f97bebf40478b9cb4241，回滾I22 5810de8d60645a06019e27f645dff7b8ae5d039e；[CI49713543496](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49713543496) 20/20 SUCCESS，初版dd29b1a6b3e0162c7febcae421d121e2defa5a32 CI49713339764 19/19 SUCCESS，packetforcing job153138959271、packetprefix job153139650329 日誌核實。VERIFIED_REMOTE_NATIVE_SELECTED_PACKET_FORCING_PREFIX，2窗口總1ms、2雨/2海域重置、2水入/1水出/1固體出口窗口、1真remap及後續advance，終head a7e392344373759ca10776d70764893c1b7aa7a7160fece1b3fcd8338b24d301。重用spatial.ocean_mask BFS及native coast/step順序，實際外露native面種子、內部seam不種；降雨精確SI入共同水庫，開步有限海域stage/concentration與水力外面共用，gross水/碳輸入總量不得超原庫，禁止同期借庫；重置水/孔水/懸浮固碳及動量帳本，開步海mask限制E/D/B；串並行及重開一致、微小海庫拒絕DB不變。原生區域限定，無區域降雨/大氣庫存、閉合stage平衡、原生微步等價、全球海洋PDE或外海床載。單窗口profile準備雨11.804ms、水力12.429ms、稽核碳29.482ms、動床源43.489ms、結算收據13.253ms，合計110.458ms，源+稽核66.1%，非長窗或加速比較。可選--reuse-verified-prefix同可信進程/不可變model及genesis、已完整物理核實每一舊row仍交易內重讀SHA256，新增完整重播，fresh reopen full、預設full、排程稽核不變；完整oracle/事件等同、改內容重hash及截斷拒絕、重開空cache。5配對同歷史重複verify全一致5/5較快，中位671.566→13.688ms，49.06x/97.96%少，僅此重複驗證非全引擎/長窗，無分數膨脹已解決宣稱。I20私人ZIP SHA256 82f5295e47ba90d28266193502a24d1800996272a3fe0c31649def4eed91b369及unzip -t本輪實測PASS；本地git ls-remote DNS exit128，未復原完整私人鏈或新增原始DB，原690/490/490ms及prefix440/240/200ms不變，原1s NOT_EVALUATED，歷史15.7249046% FAIL。報告docs/m1_integration_i23_candidate.md及補丁清冊已更新。I24優先可信前綴下實際三窗口及更大有界尺度+完整oracle、精確分數源/碳profile、復原原始海岸鏈並續原始gate/同genesis比較，視障礙再接異質粗化/區域mask。10%/strict shrink、正式M34/main/runtime/CSV及E017/E018 NOT_ADMITTED不變，M1 NOT_ADMITTED。


## 2026-12-16｜M1-I22 既有原生FC/WP床載與侵蝕共同支付（有界核實）
最新核實紀錄 [5810de8d6064](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/5810de8d60645a06019e27f645dff7b8ae5d039e)，實測checkout 0977a49353d1873a8c28d29d8667781b442407e2，回滾I21 05110fe48dbf71276241c0a763befb02e7e5f3a3；[CI 49711702904](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49711702904) 18/18 SUCCESS，packetbedload job153133556427 日誌核實：2 advance/1ms、128非零床載及128床碳收據、13跨native區域界面、85侵蝕、1真refine及後續advance；開步E+B共同供體、禁止同期借庫、重複需求拒絕、海陸水固碳總庫、串並行及恢復一致，VERIFIED_REMOTE_NATIVE_SELECTED_PACKET_BEDLOAD。既有native registry blob 9f1e130a1613baaaee41b8a272f7f1740fc966f2/原生quartz-0p8mm參數及M268支付契約移植至同一packet core的可選packet_bedload模式，原生Manning剪力/FC/WP七項直接JS材料對照通過；分時source使用水力後狀態，非原生微步等價，區域石英假設、無海mask/外海床載/多礦物/場域驗證。首版055b0be9b746bc2c3c51bfe7dbfe2de86f2a06d0 CI49711626530 18/18但分數位元診斷誤用十進位無效，已修正十六進位並保留失敗診斷，兩版物理head相同82d6140461c08266cdf2f7ec1468b57e6f3765a97d5e14a9ec236ea522adfa1f。5組索引/掃描配對完全相同且5/5較快，中位1.124536→1.076991ms（少4.23%，僅小型需求支付非整體加速）；完整verify一窗口0.115333401s、兩窗口含remap 0.488707887s，最大精確分數位元665→4212，歷史長度不同不是速度對照，長窗口NOT_RUN。I20私人ZIP原檔SHA256 82f5295e47ba90d28266193502a24d1800996272a3fe0c31649def4eed91b369及unzip -t重驗PASS；本地Git DNS失敗，未恢復完整私人鏈/原1s及重播續跑，原690/490/490ms及prefix440/240/200ms不變，歷史15.7249046% FAIL，原1s NOT_EVALUATED。報告 docs/m1_integration_i22_candidate.md 及補丁清冊已更新。I23優先原生連通海域重置/降雨共同庫存相容，並行精確分數各階段profile及可信前綴重播優化、同genesis原始gate與獨立環境。10%/strict shrink、正式M34/main/runtime/CSV及E017/E018 NOT_ADMITTED不變。M1 NOT_ADMITTED。


## 2026-12-16｜M1-I21 有限海域真正接入共同動床AMR（有界核實）
最新整合候選紀錄 [05110fe48dbf](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/05110fe48dbf71276241c0a763befb02e7e5f3a3)，實測checkout 540837689c37ee43faf118a350b25de0fda269df，回滾I20 357c799a3f0be9514a64f8faf70a3cf79dfff683；[CI 49710312412](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49710312412) 17/17 SUCCESS，packetocean job153129000839 日誌核對：2 advance、2水交換/2碳交換窗口、1真remap、1重分後advance，head [3,1,1000000,28fb00021c8b14384be8cb83a9783b0e5f993095913943a717ec5b3a2d6c8f92]。實際外面/海庫連續性、海陸水固碳總庫、陸地net、串並行事件一致、重開恢復、內面誤用拒絕及微小海庫超支拒絕DB不變。VERIFIED_REMOTE_NATIVE_SELECTED_PACKET_OCEAN，兩窗口1ms，不是完整1s/長窗或正式准入；未列非零泥沙收據數、雙向交換或分碳種覆蓋，不冒認。報告 docs/m1_integration_i21_candidate.md 及補丁清冊已更新。I20私人ZIP回讀1303155bytes、SHA256 82f5295e47ba90d28266193502a24d1800996272a3fe0c31649def4eed91b369一致、unzip -t PASS；未重建全鏈、無新DB。無新profile/效能實測，原始海岸續跑690/490/490ms、重播440/240/200ms不變，原始gate NOT_EVALUATED，歷史15.7249046% FAIL；保留10%/strict shrink、M34正式LATEST/main/runtime/CSV、E017/E018 NOT_ADMITTED。下一輪I22優先原生FC/WP床載/侵蝕共用開步活動層供體，長窗精確分數profile與原始1s/replay及同genesis尺度診斷。M1 NOT_ADMITTED。


## 2026-12-16｜M1-I21 候選接續（尚未核實）
候選提交 [540837689c37](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/540837689c37ee43faf118a350b25de0fda269df)，dev/m1-integration，回滾且最新已核實 I20 357c799a3f0be9514a64f8faf70a3cf79dfff683 不變。CI [49710312412](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49710312412) 初次回讀 QUEUED，非PASS；先核對最終 packetocean 與全部舊矩陣結果及實際checkout，再修正或更新核實指標，不得直接晉級。I21重用I16有限庫settlement、I14實體外面政策、E018 open及R02 worker/碳傳輸；按精確edge重新映射共同網格外面，拒內部native seam；packet source動量增加外部net；海陸單庫總水固碳及陸地net檢查，AMR保持海庫。新增有界兩窗口serial/worker/recovery/真remap/超支拒絕測試，尚未執行核實。候選報告 docs/m1_integration_i21_candidate.md，補丁清冊 docs/m1_patch_integration_register.md 已記錄NOT_RUN。此輪本地Git DNS失敗，未進行原始海岸續跑、profile或新增私人DB；原I20私人恢復pin及原始1s、歷史失敗、10%/strict shrink與正式M34/E017/E018狀態不變。接續優先讀取CI實際結果，修正候選後再做床載共用活動層供體與原始gate、長窗profile。M1 NOT_ADMITTED。


## I20 遠端最終補充｜2026-12-16
首輪三窗口 CI 49708252324 job153122125772 最終 FAILURE exit124（240s逾時），已完成5組政策比較但無三窗口最終物理結果。不得冒認較長演化通過，亦未觀察守恆斷言失敗。兩窗口16/16核實範圍不變；後續優先profile精確分數成長及完整重播成本，不降低物理精度。最終報告提交 357c799a3f0be9514a64f8faf70a3cf79dfff683，原測試checkout a40993de0e2115819cadd0bd52a10e0dd6aaa38c 不變。

## 2026-12-16｜M1-I20 既有成果整合：共同動床網格實際動態AMR
固定紀錄 [70f625aae63c](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/70f625aae63ca319428e49197bc6f3e45afa5a56)，實測checkout a40993de0e2115819cadd0bd52a10e0dd6aaa38c，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/70f625aae63ca319428e49197bc6f3e45afa5a56/docs/m1_integration_i20_review.md)，dev/m1-integration，回滾I19 4598c33d09cccb73fadc54cffe01a402dfd5b60a。[補丁整合清冊](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/70f625aae63ca319428e49197bc6f3e45afa5a56/docs/m1_patch_integration_register.md) 已更新。40/30/15/10/5浮動優先、重用先於研究、三輪轉向不變。
既有manifest/JointModel/world/ledger新增可選packet_amr（需packet_morph及fixed_native_exchange）；抽取R02-24 rank供舊新共用，實際共網格depth jump含原生界面，區域cap/floor/冷卻/保護與能量預算不變。重用R02-17 groups/energy、I19封包幾何；R02-21單密度remap需相容adapter，單一區域fan8父格細化/相容合併、保留按面積正規化的活動/下方封包排序、datum/height/target密度、廣延水/q/泥沙/孔水/碳；僅相同profile可合併，拒異質，不均化地形。原生網格固定、未改庫存，remap同tick、epoch+1、實際重建界面與context供下一水力/動床運算。不增平行引擎/帳本；舊I18/I19及正式驗收基準保留。
[CI 49708632353](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49708632353) 16/16 SUCCESS；packetamr job153123371269：2 advance/4微步、1真refine/epoch1及其後真非零界面水力/動床advance、同質細化再合併控制1（非動態演化後自動coarsen）、異質拒絕1、配置拒絕1、舊proposal拒絕DB不變1、重開恢復1、3真spawn、完整串並行事件一致、水固碳動量精確remap守恆、不創造表面能。head 91dff673823d34ecbdee222d456fb88dc432857c16d4d6c49cb7f2e4d0048029，終1ms/epoch1。VERIFIED_REMOTE_NATIVE_SELECTED_PACKET_AMR。初版c35afb28b2d02594b6f7219e9982b54782277a77，三窗口測試run49708252324其餘15組PASS、新組在報告時仍執行、未核實，精確分數/重播成本疑因未profile；改兩窗口有界診斷保留真正細化後物理測試及舊proposal拒絕，未降低求解精度。5組配對重用已核實開步網格相同完整結果、5組較快，中位73.323817→56.652578ms（少22.74%），只代表小型AMR選擇非整引擎。仍未測演化後自動合併、異質床物理降階/原生網格自適應/床載/FC WP校準/有限外海/雨/sea reset/ratio2及正式獨立環境。
歷史M0R268 layered_remap原檔重跑576重分、9152 owner/18432 child檢查、6拒絕、4案例各24步/重分全trace一致；保留細格只重分所有權，非真正縮減物理網格，不直接冒認異質coarsen。原始genesis審核f2/f4各25/25父格內均等高複製，合計床質量與表面水匹配粗格；無獨立次格地形，不虛構relief/借細格演化結果通過粗格驗收。次格壓力等研究未接入原gate；下一步真實原生海洋重置與侵蝕/床載/出口尺度診斷、同初始條件獨立比較，不拼接物理歷史。
原始v6重建377源檔及I19 DB核實；streaming啟動拒絕未執行，改同步成功，中細480→490ms粗690不變，2命令20步/累積1670、水固0ng/0 CFL重試，全舊journal/outbox前綴相同、SQLite/外鍵/chain/export核對。共同490ms/491樣本出口478.452405009854/968.285442567197/1302.190831104982kg，差25.641816895181757%、strict shrink true僅短診斷，1s NOT_EVALUATED。細原I18固定DB與I19證書全trace/terminal核實後實際續播190→200ms/1命令10步，prefix440/240/190→440/240/200ms，僅新後綴執行，同求解器非獨立主機/異求解器。證書sha 6ddf605db684f9e6902605848dba4166c6dd3f9ffb197bc7dab7d899ee0ef6f0，原I18 DB需保留供續播。私人Library 引擎/M1_I20_coast_continuation_DELTA.zip 1303155bytes SHA256 82f5295e47ba90d28266193502a24d1800996272a3fe0c31649def4eed91b369，I19/final固定base、0/287/1082變更blocks、19檔重建逐字一致、Library回讀cmp一致；tools/m1_coast_i20_delta.py blob 14e9a1a61f982d46ce7c64a1222c338eb4061919 本地遠端一致。DB pins/證書/恢復命令見報告，私人DB不公開。
下一輪I21優先重用I16有限海域settlement接實際共同動床AMR外面，禁止原生界面成外面、同窗借庫，原生FC/WP床載需共用開步活動層供體；並行長窗精確分數成本實測優化、原始1s/replay與尺度診斷。E017/E018正式未准入，歷史15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1 NOT_ADMITTED。


## 2026-12-16｜M1-I19 既有成果合併：共網格封包動床、孔水與碳實際回饋
使用者新方針：先查既有成果/原驗證/適用條件，再直接重用、修依賴、接共同核心、驗證；只有不足才研究。不讓補丁清查成長期獨立研究，不刪原基準、不強行合併、不以數量算進度。40/30/15/10/5浮動優先權重、三輪無實質突破轉向。新增持續更新的[補丁整合清冊](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/4598c33d09cccb73fadc54cffe01a402dfd5b60a/docs/m1_patch_integration_register.md)，記錄來源blob/用途/核實範圍/依賴衝突/整合狀態/下一步，針對M1障礙而非宣稱完整歷史清查。
固定紀錄 [4598c33d09cc](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/4598c33d09cccb73fadc54cffe01a402dfd5b60a)，實測checkout 4ef88d5dd67fa27a4dd74c96f94e201e13800bad，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/4598c33d09cccb73fadc54cffe01a402dfd5b60a/docs/m1_integration_i19_review.md)，dev/m1-integration，回滾I18 94a27948c14c1d74a61e863e11f886e799f4f83c。初版e3814c0a27587b4d10258f4d49dbed94623041cd六路徑、優化三路徑；既有共同網格manifest/JointModel/ledger/CLI新增可選packet_morph（fixed_native_exchange之內），直接重用T06/R02 source、M204 bulk_pore、M216 pore_transfer、R02-25 advect/exchange、audit_sided。原生layer單材料精確排序相容實作，開步活動層限額、沉積phi1、補埋target、相鄰同類合併；AMR單密度床轉phi0且target床質量1/3，明示新假設，不改初始高度/質量。實際侵蝕/沉積/孔水/碳四載體與下輪水力回饋，原生ng微小孔水容差只開步允許並支付超額，無調datum。沿用R02有界黏性剪應力與線性沉降，非原生石英FC/WP等價校準；bulk bed碳均勻、無層別碳/化學/床載/地下水流/動態AMR/有限外海/雨/sea reset/ratio2；原始schema21及I18固定床保留，沒有新增平行引擎/刪重複基準。
[CI 49691204502](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49691204502) 優化15/15 SUCCESS；nativepacket job153065086063：factor1東接，2 advance/4水力微步、78侵蝕/108沉積（30原生）/108床高改變、104孔水吸收/19釋放、123局部碳收據、2拒絕配置/活動層超支、1偽造拒絕DB不變、1重開、3真spawn、完整串並行事件一致；第二窗口以實際新床高重算同收據並與舊床高控制不同，水固碳精確守恆及雙側動量含孔水作用。head e7d129f54c66458dfbd9e156d149963f2ff64597655825198c9a0d5a7dd25e82，終1ms/epoch0。VERIFIED_REMOTE_NATIVE_SELECTED_PACKET_MORPH。重用不變關閉床幾何，7組交替配對完整輸出一致/6組更快，中位126.689631→122.762376ms（少3.0999%）；僅小型同條件串行窗口，完整驗證保留。初版15組也PASS；其餘舊模式PASS非共同模式全部接通。
原始gate依賴稽核：固定schema21仍用pin原生方格材料kernel/sea reset，未使用M0R268 connected_subgrid、subgrid_fill_spill、subgrid_pressure；三舊研究原檔本地重跑PASS（228幾何query/12634逆解/912適配檢查；3解析case/2network；8截面case），證據與sha見清冊及私人備份。這些是離線支撐/蓄水/截面壓力控制，未證實能解完整一秒泥沙收斂；需要真實次格地形/支撐、同初始條件新可比候選，不拼接物理歷史。E017/E018舊候選通過部分測試非正式准入。歷史commit文字搜尋無結果，改直接讀固定源及交接，非完整歷史清查。
原海岸I18三DB與377檔native源重建核實；中細460→480ms粗690不變，4命令40微步/累積1650、水固0ng/0 CFL重試，全舊journal/outbox前綴相同、SQLite/外鍵/chain/export核對。共同480ms/481樣本出口449.562654126714/923.605894112586/1256.783018531574kg，差26.51031399264706%、strict shrink true僅短診斷。細從genesis重播因預算24.3205s只到170ms/19命令，無新進度；新證書pin+全trace/terminal/原DB驗後真實續播170→190ms兩命令20微步、8.8539s，fresh+continued共190微步，本輪實增20ms，prefix440/240/170→440/240/190ms；同求解器，非獨立主機/異求解器，恢復工具要求相同目標DB SHA。私人Library 引擎/M1_I19_coast_continuation_DELTA.zip 2174275bytes SHA256 7913cdc882886d9314823fd9181fa86752fcb82fbfc785800836023533ed6492，I18/final固定base，0/505/1967變更blocks，22檔重建逐字一致且Library回讀cmp一致；tools/m1_coast_i19_delta.py blob ac7a4cc2b395e8fd69ed0709d1c6ae25389fc1f7 本地遠端一致。DB pins/證書/恢復命令見報告。私人DB不公開。
下一輪I20先重用R02 AMR政策、守恆remap及歷史layered_remap，接共同網格封包/孔水/碳及物理面更新，拒異質不可合併床；再查原生FC/WP床載與活動層整窗共用供體、有限海域。並行原1s/replay及針對次格支撐的可比較候選，不反覆純清查。歷史15.7249046% FAIL、<=10%/strict shrink、原1s NOT_EVALUATED，E017/E018未准入，M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1 NOT_ADMITTED。


## 2026-12-16｜M1-I18 主程式建設：原生海岸與AMR共用固定床實際通量支付
固定紀錄 [94a27948c14c](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/94a27948c14c1d74a61e863e11f886e799f4f83c)，實測checkout 09f669b1f7f5e17fa79fdcb242e7426adbb4bb9a，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/94a27948c14c1d74a61e863e11f886e799f4f83c/docs/m1_integration_i18_review.md)。初版5a83be5e32762bae8da63721b980b701cf5672f6六路徑、優化兩路徑。既有manifest/JointModel/CLI/world/ledger新增可選fixed_native_exchange；原生實際joint genesis（5000→0 setup）與AMR轉入單一精確廣延狀態，不雙持權威庫存，原床封包/孔水/基準及來源pin保留。重用I17真實面分割與兩次stitch、核對面集合及面積、原反射界面改同網格內面；既有E018 subcycle_bed同步串行及三區域spawn、雙側動量含牆床作用、供體預算含內部面、CFL及R02碳advect共用面支付，水固碳精確合庫。非兩套未改原生求解器同時耦合，原schema21獨立保留，不改源pin；本模式凍結床孔水與mask、封閉外牆，無雨/sea reset/動床床載/孔水交換/動態AMR/有限海域/ratio2同時運行，僅genesis遷入非演化態遷移。真正有界物理交換非正式權威。 
[CI 49596717498](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49596717498) 14組全部SUCCESS；nativeexchange job152728617546：2案例factor1東接4.5/6m、4 advance/8微步、16原生→AMR/24反向非零水面收據、24泥沙/40碳面收據（集合重疊）、3真spawn PID、2偽造拒絕DB不變、2配置拒絕、2重開恢復、串並行完整事件相同。heads 63bf12f85bc4f9ca834f4821d8889215d57d2c5f5698409a215a904cbe4dbc92 / 00eb565c4fd7f32ac1f7e527743dbff3c72f0c5388ca486c8d9fa763b8019698。其餘13組PASS不代表已共同運行。VERIFIED_REMOTE_NATIVE_SELECTED_FIXED_EXCHANGE。優化重用已驗證陣列及固定幾何，5組交替配對完整輸出一致/5組更快，中位36.871847→26.985099ms（少26.81%），限小型串行窗口、非整引擎或kernel加速，完整串行交易驗證保留。I17回滾859ea28d93981b9fac1c9063a5f8ef6ed7c73b4e。
原海岸I17三DB SHA核實；兩次容器啟動方式失敗未執行，改同步成功；中450→460ms細440→460ms、粗690不變，3命令30微步/累積1610、水固0ng/0 CFL重試。stdout有重複混入，保存原log並從完整嵌入JSON核對progress及DB SHA；全舊journal/outbox前綴相同、SQLite/外鍵/chain/export核實。共同460ms/461樣本出口394.919213130113/836.002374983767/1166.183617209908kg，差28.31297210435%、strict shrink true僅短診斷，1s NOT_EVALUATED。從genesis重播粗440ms/46命令、中240ms/26命令，逐收據/chain相同、原DB不變；prefix400/210/170→440/240/170ms，680微步含前綴、實增70ms，同求解器非獨立主機/異求解器。私人Library 引擎/M1_I18_coast_continuation_DELTA.zip 1874266bytes SHA256 b641b19a5e6eb7c5f1d9402f12cd55cbb3c101902eb4b02b6b52cff5892b9a68，I17/final固定base、0/282/1953變更blocks、18檔重建逐字一致、Library回讀cmp一致；tools/m1_coast_i18_delta.py blob 1a90c4aa239d5c6243638769d8345992b7d16531 本地遠端一致。DB pins/證書/恢復命令見報告，私人DB不公開。
下一輪I19優先共網格的packet-aware動床源項、局部孔水與碳交換，保留原生參照；再接動態AMR與有限海域，避免再擴純固定床案例。並行原1s/replay及E017/E018正式驗收；40/30/15/10/5浮動制度及三輪轉向不變。歷史15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1 NOT_ADMITTED。


## 2026-12-16｜M1-I17 主程式建設：原生海岸與AMR實際空間支撐匹配
使用者重新確認建造優先40/30/15/10/5（主程式/整合權威依賴/原始准入與物理修補/回歸效能/必要獨立補丁），浮動調度非實測工時，取代較舊方針。三輪無突破轉向，不降低原驗收、不以共同時鐘/幾何/測試數冒認物理接通。
固定紀錄 [859ea28d9398](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/859ea28d93981b9fac1c9063a5f8ef6ed7c73b4e)，實測checkout adf6560b090c7c24a5ce114dad571695057418cd，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/859ea28d93981b9fac1c9063a5f8ef6ed7c73b4e/docs/m1_integration_i17_review.md)。5路徑原子提交；既有manifest/JointModel新增可選native_interface，原生正方格local-static北上轉換（原生qy向南為正），重用Patch/stitch精確twice-mm共用面分段，綁原生面索引/AMR實際外面/雙所有者/法向/長度，拒重疊、未映射邊接觸、同面外部海域重複設定。原生唯讀投影保留ordered active/substrate、porosity packet0/1/2（同石英材料非三礦物）、固定datum、target、水孔水泥沙SI及廣延比動量、理想有理孔隙率與原容差；由原生狀態推導而非第二權威庫存，既有事件開閉pin及AMR重算。非packet-aware AMR求解器、未遷移床層/新增碳投影/實際通量支付；原生與AMR仍各自反射邊界，MATCHED_SUPPORT_NO_EXCHANGE，不冒認已接通。[CI 49594256190](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49594256190) 13組SUCCESS，nativeinterface job152719797276：東/南x三factor共6幾何案72面片段、每案5m精確覆蓋、3配置拒絕、1製造packet/動量方向對照、真原生factor1+區域spawn世界2 advance/4區域微步、1 AMR/1重開恢復，原生投影不因AMR改變，head d5a07484d60b406d21a10d3443d8c0df91fc24c311637b9f5c7c70e3fcb12743，終1ms/epoch1。其餘12組PASS；北/西測例與真界面支付NOT_RUN。VERIFIED_REMOTE_NATIVE_SELECTED_MATCHED_SUPPORT，無新效能對照，不稱加速。I16回滾306776ce435eb3e4a3e2b4ce7ec9677d6622cd96。
原海岸沿I16固定v6續跑，第一次目的地已存在在複製前安全拒絕，改用新DB檔路徑後細430→440ms，粗690中450不變；1命令10微步/累積1580、新8400水面20480固列、水固0ng/0 CFL重試，全部journal/outbox舊prefix相同，SQLite/外鍵/chain/export核對。共同440ms/441樣本出口344.397347592770/750.911743037178/1075.966519363912kg，差30.2104917278%、strict shrink true僅短診斷，1s NOT_EVALUATED。從genesis重播粗400ms/42命令、中210ms/23命令，逐收據/chain相同、原DB不變；prefix380/190/170→400/210/170ms，610重播微步含舊前綴、實增40ms，同求解器非獨立主機。私人Library 引擎/M1_I17_coast_continuation_DELTA.zip 947041bytes SHA256 a0b1f7419c9dfeb3222cc09582d3e42dc50f7a86729752de29700300f2ad866e，I16/final固定base，0/0/1051變更blocks，16檔重建、3DB及2證書與Library回讀逐字一致；tools/m1_coast_i17_delta.py blob 93abeb24f82f5c0094942979ad7b7e94b4bc2268 本地遠端一致。DB pins/證書/恢復命令見報告；私人DB不公開。
下一輪優先真正同一界面水力通量支付：替換兩側原反射通量、保留雙側動量、整窗供體預算含內部面及精確單位/量化、packet與孔水/碳載體；不得事後任意注入。若完整接合受阻，可先建有界全濕固定床相容交換候選，不能冒認完整動床。並行原1s/replay及E017/E018完整驗收，不重複純幾何短測。原M1 15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1未准入。


## 2026-12-16｜M1-I16 主程式建設：有限共享海域、載體相容稽核與原海岸續跑
固定紀錄 [306776ce435e](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/306776ce435eb3e4a3e2b4ce7ec9677d6622cd96)，實測checkout e5bec258bb6e0799cf88201174e9622063af0d87，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/306776ce435eb3e4a3e2b4ce7ec9677d6622cd96/docs/m1_integration_i16_review.md)。六路徑原子提交，重用R02-07原Reservoir/settle、I15真區域worker與串行重播；regional_open選擇有限pool及兩patch外面，開步共同快照、水位datum+V/A及沙碳濃度，兩微步整窗gross水沙碳不得超開步庫存、不借同期入水，拒絕整交易不裁切，水沙碳海陸合庫精確閉合，AMR不改外庫，外界反作用分配靜止支撐。固定面積均混庫，兩微步後更新，非海洋PDE/動態海洋動量/多頻開域/原生schema21接通；舊固定stage事件不改，無新速度實測。[CI 49592445996](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49592445996) 十二組SUCCESS，finiteocean job152713257140：2案例、4 advance/8微步、2 AMR、4水位變化、4水碳gross入陸窗口/2出陸窗口（可重疊）、2重開、3配置及零net拒絕、2實際超支拒絕（worker proposal及serial commit，DB逐字不變），串並行最終完整事件/head/inventory一致。VERIFIED_REMOTE_NATIVE_SELECTED_FINITE_OCEAN。I15回滾6825db53cdd045ab76a01ce80565069d8f790ba4。
原生相容本地唯讀稽核25/100/400格：水孔水ng→m3、固體ng→kg、q乘面積精確往返，合庫精確；三尺度均有porosity packet0/1，單材料1600kg/m3壓縮最大床高差1.0293493665e-6m、孔水容量超額最大1.2992943045e-7m3，不能直接合併或調datum掩蓋。原生內部connected sea reset、正方格及整數ng不同於AMR fan8外面；需同座標支撐/保留packet與床載/雙側動量，原水列無逐面動量，禁止猜測。稽核本地inline實跑，包裝tools/m1_coast_spatial_audit.py加pin護欄未另跑，非遷移。
原海岸沿I15固定v6續跑細410→430ms、粗690中450不變，兩次啟動參數/目的地錯誤在建DB前拒絕，修正後2命令20微步/累積1570、新增16800水面40960固列、水固0ng/0 CFL重試，三DB journal/outbox舊prefix一致，SQLite/外鍵/chain/export核對。共同430ms出口320.658073003976/709.350668535035/1031.044298430757kg，差31.2007573666%、strict shrink true僅短診斷，1s NOT_EVALUATED。從genesis重播粗380ms/40命令、中190ms/21命令，逐收據/chain相同、原DB不變；prefix350/170/170→380/190/170ms，570重播微步含前綴、實增50ms，同求解器非獨立主機。私人Library 引擎/M1_I16_coast_continuation_DELTA.zip 1546561bytes SHA256 b057010c54101d78426fef2754772e1fb909c8bb3fb4439d59f9744dd0e08e20，I15/final固定base，0/0/1929變更blocks，15檔重建、3DB及2證書與Library回讀逐字一致；tools/m1_coast_i16_delta.py blob dbb5067fc8cbdc15c4943e076b11e56a9ff5d0d2 本地遠端一致。DB pins、證書及恢復命令見報告。私人DB不公開。
下一輪I17優先原生空間支撐及packet-aware床孔水相容、實體面方向及唯一通量契約，不再重複有限庫短測；並行原1s/replay、E017/E018及完整回歸，維持40/30/15/10/5及三輪轉向、不深入碳化學。原M1 15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1未准入。


## 2026-12-16｜M1-I15 主程式建設：開放海岸真區域worker與獨立原海岸重播
固定紀錄 [6825db53cdd0](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6825db53cdd045ab76a01ce80565069d8f790ba4)，實測checkout edafcc8afede8107da3d28ff8513fed5384eae0d，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6825db53cdd045ab76a01ce80565069d8f790ba4/docs/m1_integration_i15_review.md)。七路徑原子提交，原區域worker的evaluate/route/apply辨識所屬外部ghost與沙濃度，外面設定digest綁phase token，唯一共用面及開步供體預算、CFL、局部與區域/全域稽核；重用原動床孔水及碳、AMR與交易。CLI真worker，workers=None原串行對照，commit完整原生串行重播。水力evaluate/apply真spawn，動床孔水碳仍協調端；同步ratio1、非分散權威/有限外庫/原生schema21與AMR接通，無新加速比較。[CI 49590324224](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49590324224) 11組SUCCESS，openregion job152705602579：2持久advance/4微步、1 AMR、14非零水沙碳接縫面列（同一面族）、各2外界net事件、2非法配置、1重開、2明計worker proposal（另world loop有後續proposal），2個真spawn PID、1強制程序退出、1偽造收據拒絕且DB不變，替代程序proposal一致，串並行完整最終事件/head/inventory相同，原I14固定head c87fb2f7bad544dc0d204ad13f4d2b30e2666776c0c4b0b14c6eb9f33e9f24f2，終1ms/epoch1。VERIFIED_REMOTE_NATIVE_SELECTED_OPEN_REGIONAL_WORKERS。I14回滾676c5559b474fb1e284bb7dd6e5a7f5554f4cf1c。
原海岸I14三DB/封存與v6 source_pins核對，細390→410ms、粗690中450不變，2命令20微步/累積1550，新增16800水面40960固列、水固0ng/0新CFL重試，全部journal/outbox舊prefix一致，SQLite/外鍵/identity/chain/export核對。共同410ms出口276.171274240813/628.370563416965/941.720324281236kg，差33.2741847855%、strict shrink true僅短時診斷，原1s NOT_EVALUATED。另從genesis重新物理執行粗350ms/37命令350微步、中170ms/19命令170微步，每筆收據/chain完全相同、原DB不變；已驗prefix330/150/170→350/170/170ms，新增40ms驗證、520重播微步含歷史前綴，不是完整獨立主機或異求解器驗證。私人Library 引擎/M1_I15_coast_continuation_DELTA.zip 1503521bytes SHA256 091625027a8cd517d9efcaa40fcc5a59193cb9c493ad034915b928cec734e86a，I14/final固定base，0/0/1913變更blocks，15檔重建，3DB/2 replay證書及Library回讀逐字一致；tools/m1_coast_i15_delta.py blob 784b9e9500056e1aab950e2e45aee4e4714afd7a 本地遠端一致。DB pins、證書SHA、續跑/恢復命令見報告，私人DB不公開。
下一輪優先有限外庫實際接入開域worker收據，重用R02-07 gross預算不借同期入流、明示動量支撐，再處理匹配native海岸與AMR支撐/載體；禁止任意出口注入。並行原1s/replay、E017/E018及整體回歸，維持40/30/15/10/5及三輪轉向、不深入碳化學。原M1 15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1未准入。


## 2026-12-16｜M1-I14 主程式建設：實際開放混合海岸與AMR共同運行
固定紀錄 [676c5559b474](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/676c5559b474fb1e284bb7dd6e5a7f5554f4cf1c)，實測checkout de020e37246e2b3cc0190ae696968d84b48fa387，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/676c5559b474fb1e284bb7dd6e5a7f5554f4cf1c/docs/m1_integration_i14_review.md)。既有world manifest新增regional_open，重用R02-06 advance_open、精確拼接支撐、動床孔水、CarbonModel/exchange及原AMR/SQLite交易/I13恢復。海岸候選patch外側指定水位及入流沙碳濃度，AMR後重新依實體邊辨識外面，兩相鄰patch真共用面水沙碳收付，區域水沙動量含牆床孔水項精確閉合。仍非schema21原生海岸與AMR接通、非有限動態海洋/橫向地下水/真worker開域/多頻開域；同步串行直接原生提交，不假稱worker。舊閉域及native coast不改，無新速度實測。第一輪 [49588423836](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49588423836) 十通過一失敗（無AMR觸發）；修正合成測試網格容量與細化診斷門檻，不調物理或正式門檻。第二輪 [49588764910](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49588764910) 十一組全部SUCCESS，openregion job152699934115：2 advance/4微步、1 AMR、14非零跨區水/沙/碳面列（同一面族）、各2外界水沙碳net事件、2非法配置拒絕、1重開恢復，直接與恢復head/inventory一致，終1ms/epoch1，head c87fb2f7bad544dc0d204ad13f4d2b30e2666776c0c4b0b14c6eb9f33e9f24f2。VERIFIED_REMOTE_NATIVE_SELECTED_OPEN_MIXED_WORLD。I13回滾e29d20da47ffd74d4da476794d080205e620d781。
原海岸恢復v4/R7/R8/I06–I12共10封存SHA及3 DB pins，固定I06來源377 SHA/blob，原v6續跑細380→390ms，粗690中450不變，1命令10微步/累積1530，8400水面20480固列，水固0ng、0新CFL重試，journal/outbox原prefix逐字一致，SQLite/外鍵/identity/chain/head核對。共同390ms出口235.599379697076/550.651413066591/853.420587226445kg，差35.4771350%、strict shrink true僅短時診斷，1s NOT_EVALUATED；獨立replay prefix330/150/170ms不變。私人Library 引擎/M1_I14_coast_continuation_DELTA.zip 817225bytes SHA256 aed8d0542831b3dc5e95100f8d087312d9ef09058a0ceeeb7a33e06cde84753f，I12/final固定base，0/0/1021變更blocks，9檔實際重建、三DB及Library回讀逐字一致；工具tools/m1_coast_i14_delta.py blob 8c566698df3e57157893ded16b4ea3da2c309b91 本地遠端一致。DB pins/恢復命令見報告。私人DB不公開。
下一輪優先既有真worker開邊界共用面接入、串行獨立對照及有限外庫或真正匹配native支撐；禁止任意出口注入。並行原1s/獨立replay、E017/E018、整體回歸。維持40/30/15/10/5及三輪轉向，不深入碳化學。原M1 15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1未准入。


## 2026-12-16｜M1-I13 實測確認
固定checkout e29d20da47ffd74d4da476794d080205e620d781，GitHub Actions [49587224326](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49587224326) completed SUCCESS，十組job全部success；world job [152694384289](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49587224326/job/152694384289) 原始log核對checkout及結果：5 CLI、2 advance、2 remap、2有界停、1顯式恢復、6拒絕（原3+新增3），非法歷史拒絕後DB逐字不變，合法分段/不中斷inventory/head相同；原固定head d7931a3731bbb3e47b1ebf17836ab1581516647ba8db59d6f607c13af844ae25，終1ms/epoch2。VERIFIED_REMOTE_NATIVE_SELECTED_WORLD_SCHEDULE_RECOVERY。初查queued已由本紀錄取代，I13是最新有界核實候選，仍非正式准入或全工程獨立驗收。原生海岸與AMR仍分離；原海岸續跑/私有archive恢復本輪NOT_RUN，無新效能比較。回滾I12固定fd9b1779a6c7e5909b71e224de06869293e1fd7b。下一輪優先實際物理空間接口，並行原1s/獨立replay與E017/E018；40/30/15/10/5政策保留。


## 2026-12-16｜M1-I13 主程式建設：統一執行與恢復調度驗證（待CI）
使用者重新確認建造優先40/30/15/10/5浮動權重：40主程式、30正式整合/依賴、15原始M1/物理修補、10回歸/效能、5必要獨立補丁；非實測工時。三輪無實質突破轉向，並行主程式與驗收，禁止降低標準或以補丁數、共同時鐘冒認整合。達正式准入才發布推下一里程碑。
候選提交 [e29d20da47ff](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/e29d20da47ffd74d4da476794d080205e620d781)，dev/m1-integration，父/回滾點 fd9b1779a6c7e5909b71e224de06869293e1fd7b。原子改src/m1_world_runtime.py與tools/experiment_m1_world_runtime.py兩檔，compare確認僅兩路徑，遠端head及blob回讀。原I12已明載恢復只驗步長、未驗完整調度。I13重用單一next_kind，正常及顯式恢復均於原生完整重播同一read transaction核對整段manifest事件順序（包括已ack前綴），拒絕跳過應執行AMR/錯步長/越終點，允許停在待AMR事件之前，不變更solver、schema、head格式或合法調度。新增真native ledger跳過AMR的3個拒絕案例及DB不變檢查，原合法CLI/恢復/固定head斷言保留。CI [49587224326](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49587224326) 初查QUEUED，尚未驗證成功；候選NOT_RUN（新測試未確認結果），不是最新已核實版本。無新加速證據；每次resume增調度掃描，未宣稱加速。容器DNS無法直接git clone，本輪未恢復完整私有archive或原海岸DB，未續跑1s/獨立重播。
最新已核實候選仍I12（十組選定CI，非完整驗收），原海岸粗690/中450/細380ms、共同380ms差36.6161301%/strict shrink false、1s NOT_EVALUATED，原M1 15.7249046% FAIL、<=10%/strict shrink、M34正式LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動；E017/E018未准入。海岸至AMR仍無實際物質交換，I13未新增物理耦合或合併物理補丁。
接續：先核對I13固定commit CI結果及必要修正，勿將候選升為verified直到有測試證據；優先沿I12原指引接通原生海岸與AMR實際共用物理面或既有開邊界混合支撐候選（需鄰接支撐/動量/水沙孔水/碳單位），同時恢復I12私有delta鏈及原固定1s/獨立replay；保留I12全部pin/失敗與回滾點。勿把調度修補稱為物理整合。


## 2026-12-15｜M1-I12 主程式建設：E018兩頻率實際區域水沙接縫接入

固定紀錄 [fd9b1779a6c7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/fd9b1779a6c7e5909b71e224de06869293e1fd7b)，實測checkout 540c4938b05fadab63c876c00cbfb184f275f0d1，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/fd9b1779a6c7e5909b71e224de06869293e1fd7b/docs/m1_integration_i12_review.md)。既有world manifest可選regional_ratio=2、genesis與head鎖定；真區域worker每微步細格更新primitive、粗格每兩步更新，所有格每步仍精確收付共用面，示蹤用當前extensive donor stock；沿E018原subcycle_bed ratio2獨立序列參考、CFL/供體/區域守恆、原動床孔水與碳，AMR於同步界。僅全濕混合支撐，乾態及窗內乾濕變化拒絕，不暗切模式。預設ratio1及原事件格式保留，非任意非同步或省略粗格每步收付。10路徑原子提交遠端tree核對。[run49579419668](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49579419668) 十組CI SUCCESS，multirate job152666381796兩案含獨立不同side長度、4持久advance/8微步、4 AMR remap、34非零跨區水面34泥沙面（同一面族非68獨立接口）、12混合粗細非零水面、16粗格更新觀察、6序列對照（2直接log+4交易參考）、2乾輸入拒絕、2重開，ratio2與ratio1有差，真spawn，終1ms/epoch2；閉域碳與水沙孔水守恆但未獨立計數跨縫碳。VERIFIED_REMOTE_NATIVE_SELECTED_MULTIRATE_REGIONAL_WORLD。仍非schema21海岸至AMR實際交換、非開域多頻/乾濕多頻/正式E018或完整長期引擎；無新效能實測。原海岸source不改。

原海岸沿I11 DB及固定I06 source/transport/v6，細370→380ms，粗690中450不變，1命令10新步/累積1520，8400水面20480固列、水固0ng/0 CFL重試，journal/outbox舊prefix精確、SQLite/外鍵/identity/chain/head核對。共同380ms出口216.751818860579/513.229174678165/809.715745479662kg，相對36.6161301%、strict shrink false，1s NOT_EVALUATED；獨立replay prefix330/150/170ms不變。私人檔案庫引擎/M1_I12_coast_continuation_DELTA.zip 806412bytes SHA256 1b5c6e2f0867e86d693066897198a7a417955927da130e8878e5b37d0635c719，I11/final固定base，0/0/1016變更blocks，首次restore呼叫30s超時，改新目錄成功重建10檔三DB且Library回讀逐字一致；tools/m1_coast_i12_delta.py blob 7a367cf6da038684b6748f3aa6ede560036e2f3e本地遠端一致，恢復指令/新pins見報告。無私人DB公開。12s工作預算實際11.070s含核對，非比較效能。

下一輪優先原生海岸與AMR實際空間接口，精確鄰接支撐/共用物理面/載體單位與動量/床沙孔水，禁止任意出口注入或冒認閉域接縫即海岸耦合；不相容則沿既有開邊界混合支撐建造物理一致候選，保留原schema21 gate；並行原1s及獨立replay、E017/E018正式條件與完整回歸。使用者明確不深入碳化學，維持40/30/15/10/5及三輪轉向，原M1 15.7249046% FAIL、<=10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動；M1未准入。

## 2026-12-15｜M1-I11 主程式建設：原生開放海岸被動碳輸運接通

固定紀錄 [754fbff131eb](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/754fbff131eb3c4e393c7f0935496766170dfa12)，實測checkout c44dbc6db4aed95899d73b50babe1453f2a6a281，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/754fbff131eb3c4e393c7f0935496766170dfa12/docs/m1_integration_i11_review.md)。新增src/m1_coast_carbon.py，既有world manifest可選coast_ratios四載體初始質量分率，原sea setup後初始化，重用native單微步water/E/D/T/B/dry/rain/coast收據及R02 take/decode；碳為既有載體成分而非新增質量，精確分數ng、逐載體收據閉合、庫存+累積出口=初始；與共同交易及重播接通，閉域remap不改海岸碳。明確模型限制：床沙均混碳、孔水淨轉移而非gross、入海水/雨無碳、無反應/分配化學，非校準；多微步/CFL細分收據拒絕不猜中間狀態。5檔原子提交回讀精確，原native solver及未啟用碳的事件格式不改。[run49577512463](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49577512463) 九組CI SUCCESS，新coastcarbon job152659517959一有界factor1案2 advance/2 remap、18非零碳轉移列（含出口）、2正碳出口事件、2多步收據拒絕、1重開，終1ms/epoch2 head aeb368944e75b3464e79eed54a295e3db5b1a803e634bfbee2ba4e0651788565，原無碳兩側物理state完全一致、原head d7931a3731bbb3e47b1ebf17836ab1581516647ba8db59d6f607c13af844ae25 不變。VERIFIED_REMOTE_NATIVE_SELECTED_COASTAL_PASSIVE_CARBON_WORLD_LOOP。非完整E017/開域化學/多步/長期/異質AMR/跨域實際通量/正式runtime，無新效能實測，歷史超時保留。

原海岸恢復完整v4/R7/R8/I06至I10鏈與固定I06原生來源，沿原v6續跑，細360→370ms，粗690中450不變，1命令10新步/累積1510，8400水面20480固列、水固0ng/0 CFL重試，舊journal/outbox逐字保留、SQLite/外鍵/identity/chain/head核對。共同370ms出口198.846161965621/476.884683451741/766.315877304498kg，相對37.7691762%、strict shrink false，1s NOT_EVALUATED，獨立replay prefix330/150/170ms不變。私人檔案庫引擎/M1_I11_coast_continuation_DELTA.zip 794113bytes SHA256 2bf65831434864c738481368a8cee8a84ad842e85419081bc618c8a9cbc90f15，I10/final固定base，0/0/1009變更block，實際恢復10檔三DB及Library回讀逐字一致；tools/m1_coast_i11_delta.py blob baab5136e40c76e388e10d64e8689ffcf77bca85本地遠端相同，恢復指令/新pins見報告。無私人DB公開。12s工作預算實際13.416s含核對，非硬限或速度比較。

下一輪優先E018真正空間支撐/守恆接口，重用既有開邊界及獨立支撐成果，禁止將海岸出口任意視為進入閉域或猜動量/孔水/床沙轉移；若不相容則直接接入候選開域中間微步狀態以解除碳限制，保留固定原solver，不重做閉域研究。並行原1s及獨立replay、正式E017/E018、完整回歸。維持40/30/15/10/5，三輪無突破轉向，原M1 15.7249046% FAIL、<=10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1未准入。

## 2026-12-15｜M1-I10 主程式建設：可執行世界循環、自動AMR、存檔續跑

**現行使用者核准方針（取代舊50/30/15/5及70/20/10）：** 40%非補丁主程式研究與實作、30%既有成果正式核心接入/依賴修復、15%原始M1驗收/物理修補、10%整體運行回歸/效能、5%直接解除障礙的必要獨立補丁。浮動排程權重，非實測工時。研究導向轉建造導向；先建造、整合、運行、修補、優化、驗收、推進，三輪無突破轉向，勿增加無關補丁或平行引擎，勿以同分支/共同時鐘冒認物質交換，達正式門檻才發布並進下一里程碑。舊方針為歷史紀錄。

固定紀錄 [930cc6daf014](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/930cc6daf014925bdcdc606655156da06af42113)，實測checkout 43eb00316a9c1ba7a16ef26e5d04df16c0df6e22，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/930cc6daf014925bdcdc606655156da06af42113/docs/m1_integration_i10_review.md)。新增src/m1_world_runtime.py與可執行tools/m1_world.py，直接重用I09 JointModel/Ledger/真worker/海岸/AMR，固定步長/終點、每advance後最多1合格remap、事件預算可中止、manifest pin+外部ack cursor接續、明確recover完整重播及舊head前綴/後綴步長核對。4檔原子提交精確回讀。[run49553770615](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49553770615) 八組CI SUCCESS；world job152574739513五CLI調用、2 advance/2自動remap、2有界停、1已提交未ack恢復、3非法cursor/manifest拒絕DB不變、終點再run不重複提交，分段與不中斷全head/inventory一致且同I09 factor1原head d7931a3731bbb3e47b1ebf17836ab1581516647ba8db59d6f607c13af844ae25，終1ms/epoch2。VERIFIED_REMOTE_NATIVE_SELECTED_EXECUTABLE_WORLD_LOOP。仍是分離空間候選，非全runtime啟用、無跨域水沙碳/海岸碳、舊schema21遷移、多寫者/lease或長期驗收；CLI須外部耐久保存manifest及ack（先init、run輸出到新檔，成功才換ack，勿覆蓋舊ack），recover只驗原生有效事件及步長網格、不獨立證明任意外部事件符合所有調度決策。事件數預算非硬wall-clock上限，無新加速實測。使用命令見報告。

原海岸沿I09 DB及I06固定source/transport/v6，細350→360ms、粗690中450不變，1命令10新步/累積1500，8400水面20480固列、水固0ng/0 CFL重試，舊journal/outbox逐字保留、SQLite/外鍵/identity/chain/head核對。共同360ms出口181.868900179956/441.654245388429/723.247226702772kg，相對38.9345401%、strict shrink false，完整1s NOT_EVALUATED；獨立replay prefix330/150/170ms不變。私人檔案庫引擎/M1_I10_coast_continuation_DELTA.zip 783606bytes SHA256 3de6ad34f8ba479a2d273f96ad6c288ecc8e1d8a1b1fc48a449eca7b7f2d45b1，I09/final固定base，0/0/1003變更blocks，實際恢復10檔三DB及Library回讀逐字一致；tools/m1_coast_i10_delta.py blob 82ebaec71b58370a79212a0c9e2ab0720e23032d本地遠端一致，恢復指令/新pins見報告。無私人DB公開。12s工作預算含完成已啟動命令與核對實際23.825s，非硬限/效能比較。

下一輪使用現有主程式入口真正接通守恆空間接口或明確收據的開域碳，勿再只加協調層；並行原1s/E017/E018正式障礙、獨立重播及完整回歸。歷史廣suite/完整持久碳超時保留。原M1 15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動；M1未准入。

## 2026-12-15｜M1-I09 正式核心實作：海岸與閉域共同時鐘／交易接通，海岸20步續跑

固定紀錄 [c7257745c7fe](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c7257745c7fedca3985a29de8743f0f942ccb0c6)，實測checkout 6ff5e185e610730c5410574d7e46d7a885abf877，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c7257745c7fedca3985a29de8743f0f942ccb0c6/docs/m1_integration_i09_review.md)。新增src/m1_joint_authority.py，重用schema21 coast.apply、真區域worker、CarbonModel/AMR、epoch Ledger及既有原子proposal驗證；單head/世界時鐘/交易，海岸ng質量與閉域m3水/ kg固碳各自核對，ng→kg精確視圖；海岸微步epoch與閉域拓撲epoch區別，閉域remap不推海岸時鐘。4檔原子提交遠端精確。原solver pins及門檻不動。[run49547377716](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49547377716) 七組CI SUCCESS；新joint job152552110854真Node/真spawn，factor1/2兩案4共同advance、4 remap(2粗2細)、8獨立原schema21 World及CarbonModel Ledger對照一致、16偽造12過期拒絕DB不變、4時鐘邊界拒絕、1注入海岸失敗整筆回滾、2重開重播，終1ms/epoch2。VERIFIED_REMOTE_NATIVE_SELECTED_SYNCHRONIZED_DISJOINT_CANDIDATE。仍為分離支撐，不是同空間求解器：無區間水沙交換、海岸碳、跨區AMR、既存schema21 DB遷移、lease/idempotency遷移或正式runtime啟用；未測新效能。歷史完整持久碳/廣suite超時保留。

原海岸沿I08 DB及I06固定source/transport/v6，細330→350ms，粗690中450不變，2命令20新步/累積1490，16800水面40960固列、水固0ng/0 CFL重試，舊journal/outbox逐字保留、SQLite/外鍵/identity/chain/head核對。共同350ms出口165.805905308274/407.559634001504/680.562875948615kg，相對40.1143306%、strict shrink false，1s NOT_EVALUATED，獨立物理replay prefix330/150/170ms不變。私人檔案庫引擎/M1_I09_coast_continuation_DELTA.zip 1360579bytes SHA256 dbeec8e2db27032afb5ded2fa262589968a9099f9c812f38fe3c2420e727431d，I08/final固定base，0/0/1874變更blocks，實際恢復10檔三DB及Library回讀逐字一致；tools/m1_coast_i09_delta.py blob eace87424e18eb7b79560d7e8a76a7d4e9c0ef65本地遠端一致，恢復指令/新pins見報告，無私人DB公開。streaming不支援改有界同步，無新物理調參。

下一輪優先實際守恆空間接口（水沙跨區交換或從明確收據接入原生開域碳，以E017/E018正式障礙為準），不可再僅疊協調層或假定缺失孔水/床沙轉移；並行原1s gate及完整獨立回歸。維持50/30/15/5、三輪無突破轉向、不新增無關M0研究。原M1 15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，M1未准入。

## 2026-12-15｜M1-I08 正式核心實作：共同worker／AMR／碳交易接通，海岸20步續跑

**現行使用者核准方針（取代舊70/20/10）：** M1正式核心整合、實作與准入；暫行50%權威核心/接入/補丁/依賴、30%原始驗收/物理修補、15%完整回歸/效能、5%直接解除障礙研究，非實測工時。停止大規模M0獨立研究；先整合再運行修補優化，不能只共用分支或累積模擬時間，三輪無突破保留紀錄轉向其他必要工程；保留原門檻及所有失敗、未測；正式通過才發布並推下一里程碑。舊政策為歷史紀錄，不再主導後續排程。

固定紀錄 [1aa7c9d150f0](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/1aa7c9d150f0278e6a041be159ea162193724de9)，實測checkout 486ecdfdfe6ab998a60ec9a7a5bc803035747bb5，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1aa7c9d150f0278e6a041be159ea162193724de9/docs/m1_integration_i08_review.md)。新增共同候選執行接口src/m1_candidate_runtime.py，重用CarbonModel.prepare/finish、區域worker水沙動床收據、同一外層head/context/clock、SQLite原子交易與參考完整重播；AMR粗細化與碳同帳本。不另造solver，5檔原子提交回讀吻合。[run49545407240](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49545407240) 六組CI SUCCESS，舊五組原基準比對通過；新shared job兩有界案4worker提交8步、3remap(1粗2細)、7事件全state/receipt參考一致、16偽造10過期拒絕且DB不變、真worker退出替換各1、commit前後退出恢復各1、2重開快取重播，兩終head與R02-25原有界結果相同。VERIFIED_REMOTE_NATIVE_SELECTED_SHARED_CLOSED_CANDIDATE；非schema21海岸權威遷移、非正式runtime，完整18案持久碳超時、異質粗化及全suite仍未解；無新效能數字。

原海岸沿固定I06來源及I07 DB/v6續跑，細310→330ms、粗690中450不變，2命令20新步、累積1470、16800水面40960固列、水固0ng/0 CFL重試，journal/outbox舊prefix逐字保留、SQLite/外鍵/identity/chain/head核對。共同330ms出口136.362870839407/342.956156128991/596.675305998594kg，相對42.5221469%，strict shrink false，完整1s NOT_EVALUATED；獨立物理replay prefix330/150/170ms不變。私人檔案庫引擎/M1_I08_coast_continuation_DELTA.zip 1325807bytes SHA256 a674d3bf381bb2b00d88d5870affa714eb113c99d3c6d41e211d93f8aadb260e，I07/final固定base，0/0/1859變更blocks，實際恢復10檔三DB、Library回讀逐字一致；tools/m1_coast_i08_delta.py blob 1eb7cefb0fcca4546e3fc6fd3edb1db5427d784f本地遠端一致，恢復指令/新pins見報告。無私有DB公開。

下一輪優先schema21海岸權威與共同候選接口實際接入，明確邊界、庫存、單位、時鐘映射和拒絕不相容狀態；不可冒認閉域與開域物理已統一，保留雙參考路徑。並行原1s gate與E017/E018正式條件、完整原生獨立回歸。原M1 15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動。M1尚未准入。

## 2026-12-15｜M1-I07 集中整合：原海岸中細格實際120步續跑

固定紀錄 [fea3b73d8764](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/fea3b73d876452c07eab726e17a7724a9c0c7d10)，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/fea3b73d876452c07eab726e17a7724a9c0c7d10/docs/m1_integration_i07_review.md)。VERIFIED_OFFLINE_SELECTED_COAST_CONTINUATION_EXECUTION_ONLY。沿I06固定原生source/Node transport/v6有界續跑；I06三DB pins吻合，粗690ms不變、中370→450ms、細270→310ms，12命令120新步/累積1450，51200水面121600固列，三頭水固0ng、0新CFL重試，舊journal及outbox前綴逐字保留、SQLite/外鍵/chain/head核對；舊物理replay prefix330/150/170ms不變。共同310ms出口110.390058653323/283.677501478459/515.462202307748kg，相對44.9663816%、strict shrink false；1s gate NOT_EVALUATED，不以短時差下降冒認收斂。新私有檔案庫引擎/M1_I07_coast_continuation_DELTA.zip 3816820bytes SHA256 fd6f6659f9fec945bbc2bac129b2fc807616c0e8e98e9c0f58cb71c2a4266a96；I06/final固定base，0/1804/3579變更block，實際重建13檔三DB及Library回讀逐字一致；tools/m1_coast_i07_delta.py blob dbd1941138ba44b3ce384e72ee31f154560d352c本地遠端吻合，恢復指令/DB pins見報告。streaming不支援即改有界同步，兩次16s工作預算正常完成但非一秒全跑，無新加速聲稱、無新物理補丁。下一步續原1s細/中再粗，同時保留權威核心/R02實際接口整合優先，若連續無突破依三輪轉向規則，不另開局部研究。原M1 15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不變，E017/E018仍未准入。維持70/20/10。

## 2026-12-15｜M1-I06 集中整合：原海岸求解器恢復與實際110步續跑

固定紀錄 [88c15b5114a6](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/88c15b5114a601935fe68a88056d42a531f1e52b)，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/88c15b5114a601935fe68a88056d42a531f1e52b/docs/m1_integration_i06_review.md)。VERIFIED_OFFLINE_SELECTED_COAST_CONTINUATION_EXECUTION_ONLY。固定I05來源公開匯出[run49542183273](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49542183273) SUCCESS，377程式SHA/blob及原source_pins通過，本機Node22.16.0，解除原海岸source下載阻塞（非全歷史封存恢復）。原R8三DB直接續跑，粗610→690ms/中360→370ms/細250→270ms，共11命令110新步/累積1330，23800水面55200固列，舊journal前綴、SQLite完整性、外鍵、chain/outbox/head全核對；三頭水固0ng、0新CFL重試，舊物理replay prefix330/150/170ms未延伸。共同270ms出口68.280672492423/183.854955563691/364.330239584535kg，相對49.5361802%、strict shrink false，1s gate NOT_EVALUATED，不把短時改善視為收斂。新私有檔案庫引擎/M1_I06_coast_continuation_DELTA.zip 2751483bytes SHA256 7fed87b8283f8c8da5b1ad81e32bd4169d25690e49726a402bd19a524ab8d2bf，R8/final為固定base，實際重建18檔、三DB及Library回讀逐字一致。新工具tools/m1_coast_i06_delta.py blob c13823a09eeeb4ebb0a603ea8bbbe5656a9679b3與遠端相同；來源匯出M1-I06-coast-source-artifact.zip outer SHA256 6c7fc59b605d7727e1d18683947c422bb5e0ee8dfbd50492cd7308e12224daeb 已存Library，該份首次Library回讀可見性失敗，原下載來源已驗證。新恢復命令及DB pins見報告。下一步從已恢復I06三DB繼續原1s，優先中細格，避免重做舊局部研究，保留原固定transport/分段與精確delta；完整獨立物理重播仍待。無新物理補丁合併或加速聲稱，R02與海岸權威尚未真正接成單一solver；M1 15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動，維持70/20/10。

## 2026-12-15｜M1-I05 集中整合：持久worker、粗化、AMR與有界碳載體（五組遠端測試通過）

固定整合紀錄 [cee9655b6c9f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/cee9655b6c9f60771d675cf1afa0965819283f88)，實測checkout cb13b9943bd5d26679f9ab94e45c4c8e9bcc47ab，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/cee9655b6c9f60771d675cf1afa0965819283f88/docs/m1_integration_i05_review.md)。VERIFIED_REMOTE_NATIVE_SELECTED_INTEGRATION。沿I04，固定R02-25 3b00ed011dbc原子移植15檔（5核心含1更新、5實驗、5參考）+1CI更新，11依賴blob相同、無額外改刪。五獨立matrix job fail-fast false，[run49541651767](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49541651767) SUCCESS，raw logs與7份science cmp/SHA均吻合。worker 12案24提交48步12細化12重開、48過期10偽造拒絕、2worker退出/替代、commit前後退出各1；粗化18篩選一致、24異質6零預算拒絕、6演化相容合併減42格、24advance、6重開；AMR 6案12advance、6粗化6細化、6重開、4控制、12索引對照、12冷卻12過期拒絕；碳有界2案4advance8步2細化1合併7事件對照2重開、7過期2偽造4載體拒絕、2乾薄膜33沉積列，18非持久窗口36步亦通過，歷史完整18案持久碳TIMEOUT保留。前3unittest及stitched/epoch回歸通過。沿既有快取/索引/錯頭早拒、不宣稱新加速。注意同一候選分支不等於單一正式solver：worker使用MorphModel，碳包Morph/AMR，未與worker proposal共用接口；異質粗化、完整持久碳、長期/開域/獨立校準及權威整合仍待。下一步停止擴張R02局部功能，優先正式原1s海岸gate及權威接入；用固定遠端checkout/CI繞過DNS，必要時本機恢復已核對私有封存，禁止公開私有DB；R8 610/360/250ms續跑、同1s比較、10%/strict shrink不降。阻塞則明列缺依賴並轉向必要接口或原准入障礙，不無限重試。原M1 15.7249046% FAIL、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動。維持70/20/10與三輪轉向。

## 2026-12-15｜M1-I04 集中整合：跨區動床與持久化跨epoch重映射（遠端整合測試通過）

固定整合紀錄 [8a143eaf47ec](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/8a143eaf47ec54ad2a9edf0e5d17adc04a7d603f)，實測checkout ec03c0e239d0148900103cebc2b7d4fe64eed9cc，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8a143eaf47ec54ad2a9edf0e5d17adc04a7d603f/docs/m1_integration_i04_review.md)。VERIFIED_REMOTE_NATIVE_SELECTED_INTEGRATION。沿I03，原R02-21 196f385dd808原子樹移植4ef205ff36f3：13核心（3更新10新增）、4實驗2參考，共19路徑blob完全一致，無其他改刪，11依賴相同。原I02/I03入口保留。新增有界CI，僅整合分支相關改動觸發，公開標準Ubuntu runner、只讀權限、5分鐘上限，不傳私有封存；[實測run49541080234](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/actions/runs/49541080234) job152530128011 SUCCESS，3階段皆通過且讀raw logs。I02/I03回歸3/3；跨區動床12案24窗48步、288接縫270非零、192精確分區檢查、328降釋248升填、53再濕觀測，真spawn與單程序/未分區參考一致；輸出SHA256 b217d30430e4493b77e161a6580d165c6dbe8c4dd6993382ba0e5d06ad78222d。持久動床12案24運算48步12細化12重開重播24參考一致，12初態相容往返、36過期2偽造2異質1能量拒絕；終1ms epoch1，SHA256 162d71f1d57c97851d455a637d372c0f17e6344f40d796af63305233c61c8ac8；兩輸出cmp逐字同固定基準。已接通跨區水沙/動床孔水/相容動態拓撲/SQLite事件帳本，持久化worker proposal尚未整合（跨區spawn與帳本內in-process分開驗證），演化後粗化、AMR、碳、正式海岸仍待。原I03廣suite超時保留，本輪本機git DNS受阻不冒稱本機全回歸，無獨立物理校準或新效能聲稱；原子合併及CI減少人工重複驗證。下一步直接合併既有R02-22/23/24/25相容worker、粗化、AMR與必要碳，優先整合、不再重研究；海岸1s並行障礙610/360/250ms不變。原M1 15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED保留。維持70/20/10及三輪轉向規則。

## 2026-12-15｜M1-I03 集中整合：動床、泥沙、孔隙水與乾濕回饋（局部通過）

固定整合提交 [1fd821e8356a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/1fd821e8356a3df1bc33676ddbe1b92cd716aeae)，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1fd821e8356a3df1bc33676ddbe1b92cd716aeae/docs/m1_integration_i03_review.md)。VERIFIED_OFFLINE_SELECTIVE_PHYSICAL_INTEGRATION。沿I02，選擇性移植R02-04 325345e0a87a：5既有模組補丁+3動床/孔水模組、兩原實驗與結果、新2回歸，原平床API保留。M34外SHA與269缺Python內SHA核對復原，六依賴原blob吻合；程式及結果遠端blob核對，首次branch回讀延遲後核對一致。非平床8案16窗32耦合+32凍床對照步、264源項、198升/填與66降/釋、2112局部/64全域分量閉合；乾濕6案12窗24步、1584局部/48全域閉合、35乾轉、4算術復濕（2極淺非岸線驗證）、33乾沉積，無案例錯誤。兩原science逐字相同；12選定+2新回歸PASS，廣T01–T06 60s TIMEOUT（65已記ok、停在shear，非全suite通過）。沿既有精確快取，乾濕快取/未快取相等，不重研究或宣稱新加速。仍限封閉固定拓撲fan8動床，I02跨拓撲與本輪動床尚非同一跨epoch物理狀態；未接權威持久化、真地下水、碳、開域與正式海岸驗收。下一步直接整合既有R02 stitched morph與epoch ledger/remap，再AMR及必要碳；不再重複局部動床研究。海岸原1s並行障礙610/360/250ms不變；原15.7249046% FAIL、10%/strict shrink、M34/LATEST/main/runtime/CSV、331E/13PLAY NOT_RUN/E299 BLOCKED不動。維持70/20/10與三輪轉向規則。

## 2026-12-15｜M1-I02 集中整合：E017/E018 實際物理補丁接通（局部通過）

固定整合提交 [1dd6764342d6](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/1dd6764342d632b09ee23f5e643f7a42a1aece5a)，dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1dd6764342d632b09ee23f5e643f7a42a1aece5a/docs/m1_integration_i02_review.md)。VERIFIED_OFFLINE_SELECTIVE_PHYSICAL_INTEGRATION。由R01 9b2547e7d1c1選擇性移植三物理/橋接模組及既有測試/證據，舊E018入口保留，精確庫存接E017重映射與跨epoch時鐘。四封存外SHA吻合，直接依賴及原E018 blob核對；5移植檔+新回歸測試遠端blob吻合。原生6案48續跑步、90混合窗口、6細化、24精確全域稽核、18過期拒絕、6分段一致，原R01結果重現；原E017/E018 3測試+新整合回歸1測試PASS。無新獨立研究，避免浮點回轉遺失，原audit index NOT_ADOPTED保留，不宣稱整體加速。仍限封閉全濕平床單次細化，無持久權威/碳/開域/粗化/正式E017/E018通過。海岸610/360/250ms不變，完整原生海岸依賴恢復及1s續跑待辦；不因單一障礙停止其他整合。下一步優先既有R02床沙/孔水/動床候選的必要依賴小批接入共同分支，再接帳本、AMR、必要碳；海岸正式gate並行恢復。不動M34/LATEST/main/runtime/CSV，原15.7249046% FAIL、10%及strict shrink不降，331E/13PLAY NOT_RUN/E299 BLOCKED保留。

使用者核准持續整合原則：暫行70%整合/20%整體測試與優化/10%直接解障研究；三輪無實質突破即保留紀錄轉向，已驗且條件未變不反覆研究，不以單項完美或文件數量代替整體進展，先整合再修補優化，每輪遠端回讀並如實列出實際合併、接通及仍未通過的項目。此原則優先於歷史研究排程。

## 2026-12-15｜M1 集中整合 I01：原海岸候選恢復、補丁祖先稽核

固定整合提交 [0d34a1e96633](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/0d34a1e9663393af6e15f5fef67f1555675c840c)，分支 dev/m1-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/0d34a1e9663393af6e15f5fef67f1555675c840c/docs/m1_integration_i01_review.md)。VERIFIED_OFFLINE_PINNED_STRUCTURAL_RECOVERY_ONLY。以原海岸候選507eb74255e9為整合基底，保留回滾及R02-25研究來源。三封存外SHA吻合、v4內16檔、兩delta原工具復原27/32檔，三DB pin一致。新唯讀preflight兩次報告逐字同SHA256 54ceb79d90ccd727e9029bd3bcc8080e30cae20581d8f99f7f296a11c4fc2e25；完整SQLite integrity/外鍵、原1220步收據鏈/outbox/head/時鐘及251共同樣本核對，錯factor與改一byte副本拒絕；新程式遠端blob同本地。610/360/250ms不變，共同250ms出口51.817563258404/143.270208107209/295.969093621647kg、51.5928%、strict shrink false；完整1s及獨立全物理回放NOT_RUN。Git比較R02-25為原海岸基底後裔，221 ahead/0 behind，返回261路徑（255新增/6修改）；4核心海岸工具blob相同，避免盲目合併全歷史，六修改模組先審依賴/回歸。M226及public overlay外SHA核對、尚未重建全原生；git DNS失敗，物理worker源碼恢復待辦。本輪無新物理步、無新物理補丁合併、無加速聲稱。下一步恢復固定原生source及schema21依賴，從已核對R8三DB分段續跑原1s；必要時用固定來源公開傳輸，不重複失敗DNS或開無關研究。原10%/strict shrink與全部正式狀態、歷史FAIL不改，M1 15.7249046% FAIL，M34/LATEST/main/runtime/CSV不動。

## 2026-12-15 19:45 (Asia/Taipei)｜使用者核准：M1 集中整合與補丁合併工程（下一輪最高優先）

**ACTIVE WORK DIRECTIVE / USER_APPROVED / IMPLEMENTATION_NOT_RUN.** 本節優先於下方研究紀錄、WORK_IN_PROGRESS 歷史 next 與 LATEST.json 舊排程文字；不改任何正式版本、驗收數值或既存證據。R02-25 固定提交 3b00ed011dbcbebf67c4d78b6b0630c7c70f4849 是隔離研究基準，不是可直接發布的完整原生版本；完整持久矩陣 TIMEOUT 保留。

1. 恢復完整原生候選：以 LATEST.json 所釘 M0R34、M226、M227–M267 封存與 M268 public/native addendum 為起點，核對外內 SHA、overlay 去重、原始四 CSV 與依賴；補 M268 原生 Node 回放及完整整合封存。任何缺件標 BLOCKED，不以選擇性工作區冒充完整恢復。
2. 建立單一整合候選分支（建議 dev/m1-integration，先核查是否已存在及其基底）。以原始 M0/M1 驗收表及 M268 缺口稽核建立「障礙→補丁→依賴→測試→結果」對照；按固定提交及實際 diff 去重，先小批移植已核實水力/泥沙/床面補丁，再接跨區時鐘、worker/帳本、AMR、必要碳載體；保留舊求解器、參考路徑與回滾點。不得盲目合併所有研究分支或啟用未通過候選。
3. 優先重跑原始 M1 同條件、同物理量、同解析度及原 10% 門檻收斂實驗；特別診斷共同空間支撐與泥沙分布。每批補丁後重跑相關守恆/回歸，報告原始與候選值。原始 15.7249046% FAIL 不覆寫，不以局部替代實驗或調參冒充過關。
4. 依原始准入依賴補 E017/E018（碳守恆、動態 AMR、二維分時同步等，以正式條目為準）。R02-25 持久矩陣分段重跑、精確分數成本診斷，只在直接阻斷整合或驗收時優先；保留精確參考、原門檻及所有超時證據。其他碳反應、梯度選擇、地下水及獨立研究先排後，除非有可追溯的 M1 必要依賴。
5. 進行完整原生回歸、獨立環境驗證及正式准入審核；每次工作完成須提交候選、記錄固定 commit/測試輸出/剩餘障礙並遠端回讀。M1 尚未通過，不變更 main、runtime 啟用、原 CSV、正式 LATEST/M34；保留 M2 未准入、331 E/13 PLAY NOT_RUN、E299 BLOCKED 與所有原始 FAIL/BLOCKED/NOT_RUN，依真實新證據另行記錄候選結果。

**研究准入條件：** 新研究必須先指明一個現存 M1 障礙、原始驗收條目或整合失敗、預期直接解除方式與可重跑的判定測試；缺乏直接關聯則延後。效能優化亦須以整合後真實瓶頸及同結果比較為基礎，不降低守恆/精度/驗收標準。每輪以已合併且驗證的補丁、解除的障礙、仍失敗的條目及下一個最短必要步驟報告，不以 R 編號或局部測試數量代替 M1 進度。此次只核准排程與交接，尚無新物理測試、實際補丁合併或准入結果。

## 2026-12-15｜R02-25 四類被動碳載體與精確分母成本（隔離候選，完整持久矩陣超時）
固定研究提交 [3b00ed011dbc](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/3b00ed011dbcbebf67c4d78b6b0630c7c70f4849)，分支 dev/m1-r02-carbon-carriers，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/3b00ed011dbcbebf67c4d78b6b0630c7c70f4849/docs/r02_carbon_carriers_review.md)。VERIFIED_OFFLINE_SELECTIVE_BOUNDED_PASSIVE_CARBON_CANDIDATE；完整持久矩陣TIMEOUT未通過。沿選擇性Python工作區，4舊核心blob核對，不改舊程式。碳為既有載體標記、非額外泥沙質量，地表溶解/懸沙結合/床沙結合/孔水溶解四庫，沿真閉域水沙定向收據及開步濃度、局部侵蝕沉積/孔水填釋/乾沉積守恆，既有成功remap按同母區面積分配、四庫總量各自閉合；包Morph或AMRModel同帳本原子重播，不回饋物理/網格選擇。初次原孔水零交換int0型別錯誤已修（只允原收據零），完整18案持久矩陣修後200s TIMEOUT空輸出，保留失敗。限首案各mode的2完整案例、4窗口8微步、2細化1合併、7事件完整base對照、2重開異快取重播，200溶解/115懸沙非零面通量、73侵蝕44沉積73孔釋4孔填；7過期DB不變+2全重hash偽造+4載體非法拒絕；另2真薄膜乾燥33乾沉碳列、乾態地表/懸沙碳皆0。兩有界science逐字同SHA256 acb744134a6f4f37f1fe621e0da70dc5bbf1348a0153f4f1cfcdf27446245f71。另全部12 morph+6 AMR開步非持久18窗口36微步，碳閉合/快取全輸出相等，分母位元開步28–81→輸運351–812→源項590–1105；觀察非超時因果證明。兩3:2真水力歷史每側2輪7配對ratio .9457325598834072/5勝、峰164672→168864bytes，效益弱不採預設，非整體加速。4程式3數據遠端blob吻合。下一步分批補全持久矩陣並分離分數/重播/序列化成本，先保持精確參考，才研究共享分母或可稽核餘數債務及誤差驗收；再碳邊界/反應、碳梯度AMR與worker。尚無反應/真地下水/開域/長期、完整原生/獨立主機、本輪worker崩潰/全歷史回歸，M1 15.7249046% >10% FAIL與所有原門檻/FAIL/BLOCKED/NOT_RUN保留，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-24 有界確定性AMR選擇與持久預算／冷卻（隔離候選）
固定研究提交 [39ea1e1aaca9](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/39ea1e1aaca97f7f088e8f40953ecc26d95e08dd)，分支 dev/m1-r02-amr-policy，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/39ea1e1aaca97f7f088e8f40953ecc26d95e08dd/docs/r02_amr_policy_review.md)。VERIFIED_OFFLINE_SELECTIVE_LOCAL_AMR_POLICY_CANDIDATE。沿選擇性Python工作區，4舊核心blob核對、不改舊程式。新AMRModel包原morph/ledger，持久物理/創世策略/累積地表水能量loss/末變更tick；呼叫者請求選擇而不指定dest，單母區確定性排序（先合併、再最大水深差、固定tie），低/高雙閾值、全域冷卻、保護初始細區、最低細母區數/總格cap/混合支撐限制、實際剩餘loss預算與原完整remap。6相容動床案×advance/coarsen/advance/refine＝12窗口24微步、6合併6細化、各1ms/epoch2、22→15→22/26→19→26/34→27→34（兩軸），六庫存精確閉合、每次spent累加且不超預算；每案僅一次非零loss及一次零loss，未驗多次正loss耗盡。診斷low=.001m/high=.1m、budget1e-12、cooldown500000ns、cap初始格、minfine1、保護B:r0c0，不是校準。額外4控制案各1窗口（零預算/保護/最低細數/寬死區，含cap），共4控制+12冷卻+12過期拒絕DB逐字不變；12全選擇索引/掃描相等、6重開掃描重播。兩science同SHA256 36ab5299cb376a5345e2dee34afd9efbaf23ef10009c7f410de332472655c35f；R02-23原完整局部science回歸同SHA f1693b633dec9a99c45bae5af6f0260d7b2d2519b36bc16fc61869dff8134cee。六演化網格每側10次評分、7配對全勝ratio .7294925240510196、峰26752→23964bytes，採單次face掃描保留逐母區對照；非完整選擇/物理/持久化/整體加速。3程式2數據遠端blob吻合。下一步轉碳載體守恆（溶解/懸沙結合/床沙結合/孔水分帳，輸運與重映射源項），保留AMR多正loss耗盡、長期抗振盪、誤差估計、worker包裝整合待辦。水深差proxy可能誤判非平坦靜水，尚非校準或自主排程器；本輪無新worker/崩潰/並發/全suite/獨立主機，異質合併、真地下水及長期收斂仍缺。M1 15.7249046% >10% FAIL與所有原門檻/FAIL/BLOCKED/NOT_RUN保留，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-23 演化後相容網格持久合併與精確候選篩選（隔離候選）
固定研究提交 [045d51c86b22](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/045d51c86b223527d5b3db424260c066abe6f9c8)，分支 dev/m1-r02-coarsen-screen，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/045d51c86b223527d5b3db424260c066abe6f9c8/docs/r02_coarsen_screen_review.md)。VERIFIED_OFFLINE_SELECTIVE_LOCAL_MORPH_COARSEN_CANDIDATE。沿選擇性原生Python工作區，4核心blob核對，不改舊程式。原12動床案例各1窗口，24細化母區異質bed/datum全拒；另6特設相容案例兩軸三比例、A初乾B濕侵蝕，首窗口90床沙變更列，目標母區床高/datum相容，6零能量預算拒絕、明定每密度地表水診斷預算1e-12後6持久合併成功，loss 2.0174508775950273e-15～1.5782101772068692e-14，非物理校準或完整床孔能量；六庫存精確閉合、原能量/地形限制不變，30拒絕DB逐字不變。共18案24窗口48微步，6合併減42格、合併後續物理及6重開掃描重播成功，兩science逐字同SHA256 f1693b633dec9a99c45bae5af6f0260d7b2d2519b36bc16fc61869dff8134cee。新增單母區非變更screen，精確床高/datum早拒、可能成功者仍完整remap，18案與原全掃描等結果；兩個演化3:2狀態4候選每側3輪，7配對全勝ratio .6805930652664264、峰281761→273849bytes，採新helper預設保留對照，非持久化/求解器/引擎加速。3程式2數據遠端blob吻合。單候選預算不代表累積預算、非自動AMR。下一步有界確定性AMR選擇與累積預算/最低解析度/冷卻與滯後判定，保持原嚴格remap；再碳載體及長期耦合。本輪未跑真worker/崩潰/舊全suite，仍無全原生、獨立主機、異質合併、長期收斂、真地下水及碳。M1 15.7249046% >10% FAIL及全部原門檻/FAIL/BLOCKED/NOT_RUN保留，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-22 動床跨 epoch 真實 worker 提案與提交退出恢復（隔離候選）
固定研究提交 [dec48dd611c2](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/dec48dd611c2bc04e120db5c87fbbcf477f5716a)，分支 dev/m1-r02-epoch-morph-workers，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dec48dd611c2bc04e120db5c87fbbcf477f5716a/docs/r02_epoch_morph_workers_review.md)。VERIFIED_OFFLINE_SELECTIVE_LOCAL_MORPH_WORKER_CANDIDATE。R02-21中斷前已提交，3程式2數據本地遠端blob吻合；沿選擇性原生Python工作區。R02-20 stitched增加epoch/opening可選，舊預設不改；真worker開步綁床面context/epoch/序號/世界tick/外head，協調器完成床沙孔水，提案含全狀態/物理收據/區域稽核；單SQLite交易全重播及參考重算逐字比對，R02-21事件格式不變。12案×2窗口=24提交48微步、12持久細化、各1ms/epoch1，兩真spawn PID、12重開掃描對照重播；48過期＋10偽造拒絕，evaluate/apply入口真退出各1及測試程式接替，提交程序commit前後真退出各1恢復正確，非斷電/自動監督/任務中途崩潰。兩science逐字同SHA256 636f36bef21d91a0aabc626b3db3ef25f06d638b18b51e9de5b530bcc54756a3，12終head與R02-21同；合併命令最後回歸TIMEOUT空輸出，單獨重跑成功同SHA 162d71f1d57c97851d455a637d372c0f17e6344f40d796af63305233c61c8ac8。只快速拒不相容或型別錯誤caller/proposal頭，匹配頭仍完整重播/重算，3:2濕案每側3拒7配對全勝ratio .00007687549655817637，峰3167157→1240bytes，拒絕後原DB逐字不變、同DB副本正例全結果相等，採預設保留對照；非正常求解或所有過期頭加速。4程式2數據遠端blob吻合。下一步演化後相容支撐持久合併及異質/能量拒絕，再碳載體與長時間耦合；尚無完整原生/獨立主機/真地下水/碳/長期收斂/外錨服務/自動worker監督及資源生命周期證明。M1 15.7249046% >10% FAIL、全原門檻及FAIL/BLOCKED/NOT_RUN保留，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-21 動床持久 epoch 與相容支撐守恆重映射（隔離候選）
固定研究提交 [196f385dd808](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/196f385dd808c67695a7f360dc15f4ffb1f417bb)，分支 dev/m1-r02-epoch-morph，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/196f385dd808c67695a7f360dc15f4ffb1f417bb/docs/r02_epoch_morph_review.md)。VERIFIED_OFFLINE_SELECTIVE_LOCAL_MORPH_EPOCH_CANDIDATE。沿R02-20選擇性原生Python工作區，5核心blob重新核對，未改原程式。持久狀態含精確地表水/雙動量/懸沙/床沙/孔水、datum/衍生床高、context/epoch/世界tick；R02-20完整源項/水力/孔水收據可重播，僅in-process區域演算，內層水力context仍epoch0、外層綁實際epoch，真worker提案未接。單層fan8相容支撐：核對精確多邊形及核心面積權重，六庫存精確分配、床高/datum不變、孔水容量及乾態/正性，拒異質床高/datum合併；地表水動能及含床高勢能禁止創生、損失受顯式budget，非完整床孔能量。12案×2動床窗口、48微步、12演化後持久細化、36事件、終epoch1/1000000ns、12重開掃描對照重播，24完整R02-20直接對照相等；12初態純函式零損失細化/合併往返（非演化後持久合併）、2異質+1能量限制拒絕、36過期+2全重hash床沙/孔水偽造拒絕，合計41拒絕。兩初版及最終science逐字同SHA256 162d71f1d57c97851d455a637d372c0f17e6344f40d796af63305233c61c8ac8，原R02-20單程序回歸同SHA b217d30430e4493b77e161a6580d165c6dbe8c4dd6993382ba0e5d06ad78222d。減少重複support建構7配對ratio .9817036155492745/4勝、峰10616983→10600855bytes，效益弱不採預設、保留opt-in，非引擎加速；只改預設後重跑science。3程式2數據遠端blob吻合。下一步真epoch-aware動床worker提案/完整源項重算、過期/崩潰重啟、相容持久合併驗證，再碳與長時間耦合。仍無全原生/獨立主機/真地下水輸運/碳/長期收斂/異質合併及本輪worker或崩潰驗證，M1 15.7249046% >10% FAIL與原門檻及所有FAIL/BLOCKED/NOT_RUN保留，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-20 完整動床恢復及跨區水力／床沙／孔隙水耦合（隔離候選）
固定研究提交 [640837060ff1](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/640837060ff17c47f5a10b5b3974d0810fa3316a)，分支 dev/m1-r02-stitched-morph，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/640837060ff17c47f5a10b5b3974d0810fa3316a/docs/r02_stitched_morph_review.md)。VERIFIED_OFFLINE_SELECTIVE_STITCHED_MORPH_CANDIDATE。原動床/依賴7原檔blob吻合並恢復完整audit_sided所在模組，非全原生工作區。原nonflat 8案16窗口64計數微步（含凍床對照）及closed wetdry 6案12窗口24微步，接前/後/最終原始輸出均與遠端blob逐字相同，原open/Exner實驗未重跑。新增內部受限水力provider，原公用預設不改，真區域worker兩水力步後接原床沙/孔隙水源項（協調器執行）及完整逐區水/沙/雙動量稽核。12案×2窗口=48步/24窗口，每案1ms，固定拓撲、288接縫收據270非零水沙、192逐區分量精確閉合、328床降/孔水釋出、248床升/孔水填充、53再濕事件；真雙spawn PID與單程序、同支撐原未分區完整結果一致，初版/優化/最終輸出相同SHA256 b217d30430e4493b77e161a6580d165c6dbe8c4dd6993382ba0e5d06ad78222d。末端幾何重用7配對ratio1.020581562812532/2勝，不採用；去除重複開步幾何準備及原worker已有的相同partition稽核，保留原稽核及新增區域完整稽核，7配對全勝ratio .9381689178786115、tracemalloc峰1214808→1195624bytes，採用保留參考開關；局部單程序全窗口、非worker啟停/持久化/整體引擎加速，最終相容性調整後科學重跑但未重測時序。5程式及3數據遠端blob吻合。下一步接bed/pore/datum進持久epoch事件狀態，先做可支撐守恆重映射及限制異質合併/能量；再接跨epoch worker提案、崩潰恢復、碳。尚無動床持久化或跨epoch重映射、真正地下水輸運、外部物理校準、長期收斂、獨立主機、全原生、worker新崩潰測試。M1 15.7249046% >10% FAIL、全部原門檻/FAIL/BLOCKED/NOT_RUN不變，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-19 真實區域 worker 跨 epoch 提案與程序池重用（隔離候選）
固定研究提交 [3b358430041a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/3b358430041ae8e137d05cfe15ce8fe7bfd1eace)，分支 dev/m1-r02-epoch-workers，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/3b358430041ae8e137d05cfe15ce8fe7bfd1eace/docs/r02_epoch_workers_review.md)。VERIFIED_OFFLINE_SELECTIVE_FIXED_BED_WORKER_CANDIDATE。沿R02-18選擇性Python原生工作區，原R02-12 worker與三核心blob吻合，audit_sided節錄限制保留。提案綁外head、開步庫存hash、context/epoch/世界tick/dt、完整庫存/歷史/定向接縫收據；單SQLite寫交易全重播及獨立於worker的協調器重算後逐字比較，沿用R02-18事件格式，未持久化worker身分。12案×3物理提交及2轉換，36物理提交、24轉換、每案750000ns/epoch2，兩獨立spawn PID；84過期（含重新標記head舊提案）＋4偽造拒絕、evaluate/apply任務入口各1真退出，帳本不變且測試程式以新池接替得同提案，12重開重播。兩science逐字同SHA 51449501dad769ea9254580e04391119ec5017fb1421e3948d1581829725f09a、12終head與既存R02-18完全相同；本輪未重跑原R02-18全試驗及歷史suite。重用區域池與每步重建比較，3:2濕案3步2轉換，含啟停/全重播/提交，三配對全勝 ratio .3855428297813216，候選採重用保留對照；非求解器或整體引擎加速，無記憶體量測。初次五配對於合併120s命令TIMEOUT、10 semaphore清理警告、空輸出，兩science檔已完成且一致；縮至三配對45s限時重試成功，保留舊失敗及長期資源生命周期未知。三程式及兩原始輸出遠端blob吻合。下一步恢復完整動床模組及依賴，先重跑舊動床物理驗證，再接床沙/孔隙水及守恆跨epoch，後續碳守恆；保留worker長期資源/自動接替/任務中途崩潰/在途並行競爭/外錨/獨立主機等缺口。M1 15.7249046% >10% FAIL、原門檻及全部FAIL/BLOCKED/NOT_RUN不變，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-18 真實固定床物理跨 epoch 持久整合（隔離候選）
固定研究提交 [9bfff82ed738](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/9bfff82ed7389f31f8f0d6fb5816904de56622cb)，分支 dev/m1-r02-epoch-physics，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/9bfff82ed7389f31f8f0d6fb5816904de56622cb/docs/r02_epoch_physics_review.md)。VERIFIED_OFFLINE_SELECTIVE_FIXED_BED_CANDIDATE。R02-17原程式blob吻合，原超時測試兩次補跑真spawn提交前後退出通過，舊TIMEOUT保留。四封存外SHA及855筆選擇性Python內SHA核對、14關鍵依賴blob吻合；原audit_sided節錄限制不變。真實R02-16 fan8重映射＋固定床分區水力接R02-17單SQLite事件帳本，世界時鐘/epoch/拓撲/精確床及庫存/開步狀態hash綁定，外層事件串接內部零本地時間bridge；非權威替換。12案各三物理步及兩mask轉換，36物理步＋24轉換＝60事件，終750000ns/epoch2，36同支撐未分區完整收據相等；水沙精確守恆、重映射面積雙動量及能量限制沿R02-16，F(100)寬鬆合成預算未校準。60舊開步請求＋2全重hash偽造拒絕，真物理轉換提交前後退出各1通過、12重開快取重播、兩science逐字同SHA e22cc87d7e35c9a4d35f20a063d92f936eca3379eba98955f2ee9c3b89013a54、23選定歷史回歸PASS；R02-15/16全試驗未重跑。幾何context LRU最多4，3:2濕案5事件三完整重播/側七配對全勝 ratio .7791865619243749，峰1097814→1159826bytes，保留opt-in、預設不快取；非整體引擎或長歷史成本證明。3新程式及3原始輸出遠端blob吻合。下一步接真R02-12跨epoch worker提案與失效/接替、真程序退出；再延伸動床床沙/孔隙水/碳及精確重映射。尚無完整原生/獨立主機、跨epoch worker、冷熱鏡像、可信外錨服務/可執行程式認證、動床/長期/分散式驗證，M1 15.7249046% >10% FAIL及全部原門檻/FAIL/BLOCKED/NOT_RUN保留，不動main/runtime/CSV/root/正式LATEST/M34。

## 2026-12-15｜R02-17 跨 epoch 原子事件帳本與連續世界時鐘（合成交易測試，物理未接）
研究提交 [50a557ebfe3f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/50a557ebfe3ff95fc653682393fae9b1d1e521fa)，分支 dev/m1-r02-epoch-ledger，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/50a557ebfe3ff95fc653682393fae9b1d1e521fa/docs/r02_epoch_ledger_review.md)。VERIFIED_OFFLINE_SYNTHETIC_TRANSACTION_ONLY：單SQLite FULL/BEGIN IMMEDIATE，呼叫者外部head、標準化逐字重播；advance增整數ns、remap增epoch不增時間，可信模型callback須另證守恆。原生R02依賴未完整恢復，真實水力/worker/歷史回歸NOT_RUN。合成模型兩次本地結果一致，18事件（9運算含8非零交換、9網格轉換）、終tick2000001ns、16一般拒絕＋2全重hash收據拒絕、1 SQLite插入故障回滾、雙連線順序舊head拒絕，非競爭壓測。首次子程序執行30s TIMEOUT，最終--local跳過真程序退出，0崩潰測試完成；不得宣稱崩潰/斷電恢復通過。101筆合成全重播9配對、每側10次，重用標準化bytes median .8793786346144027、8/9勝，候選預設保留對照，非引擎加速。兩實測程式Git blob相符。下一步恢復真R02-16完整依賴、接fan8及實際物理/跨epoch worker提案、連續世界時間、模型版本外錨、真提交前後退出、完整多epoch重播及實際效能；不能跳過原能量限制。R02-16仍為最後局部物理基準，R02-17未取代它；保留所有FAIL/BLOCKED/NOT_RUN及M1 15.7249046% >10% FAIL。不動main/runtime/CSV/root/正式LATEST。

## 2026-12-15｜R02-16 fan8 動態細化/合併與 epoch 重映射（隔離候選）
固定研究提交 [d799e105b622](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/d799e105b62297a629c01fef934c0211e050278c)，分支 dev/m1-r02-epoch-remap，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/d799e105b62297a629c01fef934c0211e050278c/docs/r02_epoch_remap_review.md)。VERIFIED_OFFLINE，沿R02-15選擇性原生Python工作區（非完整、原audit_sided節錄限制不變）。兩軸×三比例×乾濕12案，兩patch各移動單一fan8 mask（四母單元變更、總格數不變），前後各250000ns實際Journal物理步共24步。面積、水、懸沙、雙動量精確閉合；不變格保留庫存，細化按面積、合併求和，變更母區床面須均質。明列每密度能量損失，拒能量創生、超budget；F(100)僅寬鬆合成測試非校準。12零損失初態往返、49拒絕、源DB SHA不變、兩science逐字同 SHA c56697352d5f57729da20a1068d5019c08288009c656946aa131651661367172；R02-15完整回歸輸出SHA仍0ab0c3d38ba80e2dfbc7a86ac3c56fd302eaf3e76e45a64572b8ccb6611731e5。2304格512母區分組七配對全勝 ratio .010778592845665347、峰56656→85584 bytes，索引預設、保留掃描對照，非整體remap/求解器加速。三實測程式Git blob完全相符；遠端保存程式、報告、完整benchmark、精簡science與原輸出SHA。下一步：跨epoch持久原子轉換、可信外錨、連續世界時鐘、完整重播/重啟/中斷及跨epoch worker；未完成前不接動床權威。現僅一次前後Journal及本地時間offset、非持久鏈/全球時鐘、異質床/床沙/孔隙/碳/遞迴AMR/外域改變未實現。M1 15.7249046% >10% FAIL、全原門檻及所有FAIL/BLOCKED/NOT_RUN保留；不動main/runtime/CSV/root/正式LATEST。
 
## 2026-12-15｜R02-15 真實 Journal／worker／冷熱鏡像整合與嚴格串流重播（隔離候選）
固定研究提交 [f2d766840ba7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/f2d766840ba71c2f4b75c7e9a638689b23ad7786)，分支 dev/m1-r02-journal-integration，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/f2d766840ba71c2f4b75c7e9a638689b23ad7786/docs/r02_journal_integration_review.md)。VERIFIED_OFFLINE（選擇性原生Python恢復，非完整/獨立主機）。四封存外SHA吻合；核對最新R02依賴，本地僅原audit_sided節錄而非完整動床模組，保留限制。真實固定床區域程序＋Journal＋冷熱鏡像：12案各1.25ms／60物理步及窗口／12冷段／121拒絕，提交前後真程序退出各1恢復正確，完整物理收據與未分區一致。原候選及修後兩次science逐字一致；R02-12、13原試驗修前後逐字一致。實際重現9→9.0重hash型別篡改漏驗，修正archive/Journal重播標準化逐字比對、stream外head嚴格型別；新增7拒絕（含全重hash鏈/段/head）及2回滾。實際3:2濕源3→8窗口全更新＋全物理重播，5配對全勝，中位ratio 0.9252279639、tracemalloc峰2617429→2573113，兩鏡像425984 bytes，源626688 bytes、源SHA不變；非求解器加速/總RAM上限/磁碟減量。串流保留隔離opt-in，非權威遷移；全歷史重播、Fraction增長、並發長鎖仍待。下一步轉向動態拓撲/epoch與精確守恆remap整合，參考R01/E017/fan8；完整原生、獨立重播及M1原門檻不放寬，保留所有原FAIL/NOT_RUN/BLOCKED（M1 15.7249046% > 10%）。不動main、正式LATEST、runtime、CSV、root等權威狀態。

## 2026-12-15｜R02-14 有界熱後綴/無損冷封存鏡像（原M267儲存隔離測試）
固定研究提交 [8ec0649a1c55](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/8ec0649a1c55b14f7341b334135248b826a59131)，分支 dev/m1-r02-journal-tiers，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8ec0649a1c55b14f7341b334135248b826a59131/docs/r02_journal_tiers_review.md)。工作區重置，四封存外SHA及選擇性Python內manifest核對；實測為原M267 E018平床（非最新R02-12區域/Journal）。原R02-13 codec逐字抽共用模組，原封存import-only改動遠端已讀回但最新R02-13全回歸NOT_RUN。新Mirror非權威來源，完整源快照+物理callback/chain/外部head驗證，SQLite單交易舊前綴比較/熱最多4列8MiB/冷段/anchor原子切換，來源不刪不改。兩mask×靜水/流動/pulse共6案各3ms，72步78列、18增量同步/正常重開、18冷段72列及6熱列；真spawn提交前後各1退出恢復正確，9拒絕含全重hash偽造被物理重播拒，另熱4→1控制通過；兩science一致、23舊回歸PASS、6檔本地遠端blob吻合、另封存import-only blob已讀回。源DB1236992→鏡像753664bytes（副本小39.07%，源SHA不變故總占用未減）；32點查8熱24冷、索引/掃描7配對全勝median .37203、traced峰1772352→1690875，僅點查非物理重播。下一步恢復最新R02-12/13固定依賴、重跑原封存與實際Journal/worker鏡像整合，接可信外錨及串流全重播；不重複原M267短測、不先做權威遷移。現快照/重播仍全列物化、非RAM/總磁碟有界、無源端物理繼續運算或真獨立驗證。保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL、原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-15｜R02-13 無損分段帳本封存及完整重播（隔離、非破壞性）
固定研究提交 [225524296981](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/22552429698106c17905e05c7a5a894cca5721c5)，分支 dev/m1-r02-journal-archive，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/22552429698106c17905e05c7a5a894cca5721c5/docs/r02_journal_archive_review.md)。沿M0/R02 Journal/evolve、M98串流及M114封存取捨，不改求解器或權威庫。來源一致讀快照→獨立SQLite單交易封存、每段最多4列/8MiB raw、zlib+原始SHA/索引/完整原body；限制解壓、拒截斷/多餘/超界；外部可信genesis/context/head全物理重播。x軸三比例濕/初乾6案各2ms，48步54列18段，逐列/索引/全重播一致，關來源連線後仍可驗證，11拒絕含重算雙hash竄改物理收據，兩science一致、23回歸PASS、5檔本地遠端blob吻合。DB合計2314240→封存430080 bytes（副本小81.42%，來源保留故總占用未降），raw2393431、blob339680、最大段336083；第1至8步body增29.18–48.14%，分母未解。實際3:2壓縮level1/6/9 blob126173/101694/99203，1/6 encode median .504209、7勝，traced峰744592/735801；保留6預設、1低延遲可選；封存/源完整重播median1.051261、1勝，不稱加速。暫存fixture DB未隨repo上傳，程式與實測結果已保留，非正式世界資料遷移。下一步優先有界熱帳本+已驗證不可變冷段/外錨/跨前後綴全重播、重啟與缺段拒絕；不先刪原證據。現僅單段解壓上限非全RAM/總磁碟有界，非獨立自含恢復包，繼承選擇性audit_sided本地摘取，無完整/獨立驗證。保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL、原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-15｜R02-12 區域程序提案與本地原子檢查點整合（隔離固定床）
固定研究提交 [55d152ecf38f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/55d152ecf38ff9642fca7a76fa162fdc7c3f2b10)，分支 dev/m1-r02-worker-checkpoint，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/55d152ecf38ff9642fca7a76fa162fdc7c3f2b10/docs/r02_worker_checkpoint_review.md)。重用R02-10/11、T04/E018，共同開步head、stock digest、epoch/時間/flux/apply身分，區域輸出完整提案由原Journal獨立重算、canonical狀態與收據比較，仍唯一原子寫入；可選鎖外完整驗證+鎖內重查head，預設鎖內。兩軸×三比例×濕/初乾12案24窗48步、288接縫收據，完整journal重播及單域完整歷史相同；34拒絕含竄改/錯phase/舊提案，2真worker強制退出、提交前後各1真child退出重開正確、1確定性雙連線交錯CAS拒絕（非競爭壓測）。兩science逐位元組相同，23回歸PASS，6變更新檔本地遠端blob相同。3:2兩步提案7配對鎖外/內持鎖主體median .119454、7勝（不含取鎖與最終commit），整體提交median1.023949、3勝，不稱求解加速；保留可選。工作區重置、直接Git DNS不可用，4封存SHA核實後選擇性恢復主要依賴；audit_sided僅本地原函數摘取而非完整模組，遠端原模組不變；非完整環境/獨立主機驗收。下一步優先有界帳本儲存、無損壓縮/分段索引及可驗證封存保留與全重播，再研究動態epoch/拓撲。仍可信本機固定床、非認證/真分散或動床，保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL、原4ms超時及完整獨立驗證缺口。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-15｜R02-11 本地獨立區域程序及共同收據更新（隔離固定床）
固定研究提交 [80ce9fa4e2ff](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/80ce9fa4e2ffd865decbd6dca3f37e8209ea7348)，分支 dev/m1-r02-regional-workers，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/80ce9fa4e2ffd865decbd6dca3f37e8209ea7348/docs/r02_regional_workers_review.md)。重用T04 face_flux/E018共用exact_receipt與finish_exact、R02-09/10上下文，兩spawn獨立單worker程序，各收本區開步庫存及必要halo、唯一canonical面計算，共同收據路由、本區全出水預算不借同期入水、正性、全域CFL，協調者每步重組及最後完整獨立稽核。兩軸×三比例×流動/初乾12案各1ms，48 worker步、另48串行區域及48單域控制完整歷史精確一致，12未分區與固定舊E018相同。5248局部+576分區全域檢查、264跨區面步（104粗細、235正12負17零）、7製造拒絕（舊時間/錯owner/缺漏重複外域收據/出水超額/左右不一致），兩science一致，36回歸PASS，舊開邊界/封閉乾濕/非平床/開放動床/獨立支撐五science blob完全一致，6檔本地遠端一致。96區域更新索引路由vs掃描7配對3勝、median1.01872、traced峰867276→784828，排除預建/IPC/啟動，保留索引明示owner及降低局部分配、不宣稱加速。下一步把worker輸出接R02-10本地原子交易，綁開步head/stock及phase，完整物理重播與程序失敗/提交前後中斷測試；再做有界帳本/動態epoch。現為可信本地協調、無worker持久狀態/認證/真分散/持久提交，固定床、無動床孔隙開邊界區域運算；保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL、原4ms超時及完整獨立驗證缺口。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root與1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-15｜R02-10 本地跨區原子檢查點/完整重播/競爭提交（隔離固定床）
固定研究提交 [2942e50b27fe](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/2942e50b27fe656fac4968f382eb1671c3e2e1c1)，分支 dev/m1-r02-joint-checkpoint，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2942e50b27fe656fac4968f382eb1671c3e2e1c1/docs/r02_joint_checkpoint_review.md)。重用M0v2 SQLite FULL/BEGIN IMMEDIATE、M212中斷模式、T05/R01時鐘及R02-08/09，無新物理。綁拼接/Plan/owner/固定床/epoch、整數ns、正向共同線段及雙格身份，單筆journal同存精確狀態與完整收據/前pin/時窗，Fraction十六進位分子分母不截斷，預期head身分在鎖內比較，舊提交拒絕；verify從可信genesis物理全重播而非只驗hash。兩軸×三比例×流動/初乾12案各1ms，48接受步/264接縫收據，12提交前exit81全回滾、12提交後exit82全保留，恢復完整庫存/收據與不中斷E018一致；29拒絕含竄改收據重算hash仍被verify拒絕。兩新程序同token競爭[0,83]僅一提交，另單窗物理相同；fork首輪完成但有多線程警告，改spawn；合併雙跑第二次超時，單獨重跑兩最終science完全一致。36選定歷史回歸PASS，5檔本地/遠端blob吻合。34格3:2兩窗完整重播，預建Context vs重建7配對7勝、median .930011、traced峰2510773→2486629，排除預建、不省重播/稽核、非引擎加速。下一步實際各域獨立worker局部更新/共同開步快照/唯一物理面/同步供體預算，完整歷史對單域，再接可信本地交易。此輪僅同本地DB、固定epoch、無真雙域worker/分散共識/外部錨/認證/電源中斷證明，head/commit非每次全歷史驗證，長期帳本及分母仍增長。保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL、原4ms超時及完整獨立驗證缺口。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-15｜R02-09 獨立矩形域精確共同支撐（隔離拼接）
固定研究提交 [440a65bb0087](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/440a65bb0087f6b7b84343eb6f5a5d6d00240904)，分支 dev/m1-r02-independent-support，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/440a65bb0087f6b7b84343eb6f5a5d6d00240904/docs/r02_independent_support_review.md)。重用T01 fan8/T03/E018及R02共享面，不修改既有求解器。兩獨立矩形域同整數twice-mm座標，限完整相鄰邊、相反方向與無縫覆蓋，掃描精確交集、只分割接縫邊、不改每格面積，唯一物理線段與兩owner；canonical patch/多邊形/支撐JSON SHA256，輸入順序無關，尚未綁定Plan/epoch/time或持久提交。兩軸×500/500、500/250、300/200mm×兩非對稱mask共12配對66線段，四等解析度對單域T01重命名重排後精確幾何一致；36靜水/流動/初乾軌跡各1ms，144分區+144對照步，完整狀態/收據/水力/CFL一致，15744局部+1728分區/全域檢查，792接縫面步，9非法幾何拒絕，兩最終science一致，36歷史回歸PASS，5檔本地/遠端blob相符。80/120實際區間→160線段，掃描vs窮舉10次/側7配對全勝、median .043731、traced峰131872→16552；僅交集核，不含提取/驗證/拼接/求解，採掃描保留窮舉對照。歷史回歸及benchmark在最終驗證與digest補強前執行，核不變、最終science重跑。下一步綁canonical面身份、epoch/時間及原子共同檢查點、拒重播與中斷恢復，再做真正獨立域求解；本輪仍單機拼接後共用網格，無局部邊/多域接點/曲面/跨主機/動床分區/動態remap與獨立物理證明。保留R03/W04流量斜向FAIL、R01動量、T07分母、外部閉合FAIL與原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root與1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-15｜R02-08 同實體面單一通量與局部分區一致性（隔離）
固定研究提交 [160a56b61dc3](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/160a56b61dc3512d5b9e6e1fd555ee9027d0e06d)，分支 dev/m1-r02-shared-face，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/160a56b61dc3512d5b9e6e1fd555ee9027d0e06d/docs/r02_shared_face_review.md)。T04抽共用face_flux、E018共用精確更新核可選分區排程；單一已吻合全域網格、共同開步快照，每實體面只交正向左格owner一次，不造假牆，原面序、CFL/供體預算、水沙/雙側壓力同原版；獨立分區及全域收據稽核。兩mask×4初態×橫縱兩切，各2ms，16分區128步vs8原未分區64步完整歷史精確一致、另128步不快取一致，8未分區對固定舊T04/E018一致。8448局部+1536分區/全域檢查，512跨區面步(384粗細、276正186負50零)，4非法拓撲/排程/單owner/竄改沙收據拒絕；靜水最大差2.95705e-19，微小收據非物理流動。兩science一致，36回歸PASS，舊有限庫/開放動床science blob同，7檔本地/遠端吻合。16快照快取排程7配對3勝、median1.00746、traced峰193808→77672，排除準備/驗證；保留索引作明示所有權與局部配置減少，不聲稱時間加速。下一步獨立建網相鄰域精確共同線段/不同解析度匹配、唯一物理面身份、epoch/時間與原子檢查點/防重播，重用T01/T05/R01。現階段僅同一網格局部分區，無MPI、跨主機提交、獨立域幾何匹配或分區動床實跑；保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL與原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-15｜R02-07 有限共享均混水庫與跨區交換（隔離批次）
固定研究提交 [7ff828944ae0](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/7ff828944ae02bbf7c919998266c3fd715fa2a30)，分支 dev/m1-r02-finite-reservoir，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/7ff828944ae02bbf7c919998266c3fd715fa2a30/docs/r02_finite_reservoir_review.md)。沿既有advance_open/audit_sided及M216/R01開步gross預算概念，外庫stage=datum+V/A、C=S/V，各域共開步快照，整批驗證水/沙gross不超開步庫存、不借同期流入、net只扣一次；兩水平動量含開邊界/牆/床/孔隙，外庫反作用記外部支撐而非動態外庫動量。兩mask作不同命名域，4主情境各1ms、8批16域窗32步、2112局部+32共享全域精確閉合，8批逆序及重審一致，7/8同態舊stage比較收據改變（1空庫低於床未變）。初製造超支控制100mL未超支，補充協議僅改外庫面積至開步50mL、stage/C不變，兩域各需48.55117/47.37594mL單獨可行但共同超支整批拒絕；9拒絕含零net卻gross超支、重名等。兩science一致，36選定回歸PASS，舊4份science blob一致，5檔本地/遠端匹配。已首次驗證收據之後直接合併帳本vs重審8批，7/7勝、median .0074993、traced峰37548→13316；只是可信同次結果的彙總，不省首次稽核、不稱求解器加速。下一步優先相鄰雙域同實體面單一通量/匹配支撐/同步供體預算、單域同格對照與拓撲時鐘身分、重啟及重播阻斷；外庫純記憶體候選、不同域實際不重疊由呼叫者聲明、無CAS/持久交易/真雙域PDE/外庫動量，保留R03/W04流量斜向FAIL、R01動量、T07分母、fan8 remap、外部閉合FAIL及原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R02-06 開放邊界與動床/孔隙序列回饋（隔離局部閉環）
固定研究提交 [500330ec3f3f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/500330ec3f3f3a08ec0f2a3901f23082073b5b9b)，分支 dev/m1-r02-open-morph，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/500330ec3f3f3a08ec0f2a3901f23082073b5b9b/docs/r02_open_morph_review.md)。既有R02共用advance增explicit open入口，沿T04/E018指定外水位與精確通量、T06/M204/M216及乾沉積，不重扣，原封閉接口不變。兩mask×4合成情境各1ms，32微步16窗口均接受，2112局部+64累計全域水含孔隙/固含床/雙動量含開邊界、牆、床及吸水項精確閉合；兩水位反轉實際入後出，66淨降/釋水、121淨升/吸水、33薄膜濕轉乾、43乾沉積含第二窗口10次、12乾轉正水量；薄膜兩案外水再入仍被未飽和孔隙吸收，窗末維持乾燥，不冒認岸線推進。8案同態換舊床收據均有差異；最大床升1.29743e-7m、降2.15721e-9m，合成短測非校準。兩science一致，36選定回歸PASS，舊三份全濕/封閉乾濕/固定床開邊界輸出blob全同，5檔本地/遠端匹配。16窗口外ghost快取7配對4勝、median .99021、traced峰2690216→2544344，仍不採預設，不宣稱引擎加速。下一步優先有限共享水庫/雙域共支撐交換或有界較長/重啟驗證，重用T05/R01與M268，不重複同1ms；外庫仍規定水位非有限庫，非潮汐海洋/真滲流/校準/獨立驗證。保留R03/W04流量與斜向FAIL、局部橫流、R01動量/活躍PDE、T07分母、fan8 remap、M268外部閉合FAIL與原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R02-05 指定水位開放邊界精確帳本（隔離固定床）
固定研究提交 [200c3b310346](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/200c3b310346dd2b944ac10ee04cac2dc375668a)，分支 dev/m1-r02-open-ledger，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/200c3b310346dd2b944ac10ee04cac2dc375668a/docs/r02_open_ledger_review.md)。沿M268指定stage零外速/T04/E018共用核，明示外面索引、精確stage與入流C，其他牆不變；內部供體出口含全域出水預算、不借同窗入水；水/懸沙gross雙向與四量net分帳，牆/床/開邊界動量分開。兩mask×五合成情境各1ms，40步20窗，2640局部+80全域精確閉合、7拒絕；兩非平床靜水水沙交換精確零、最大水力分量差1.47853e-19，壓力收據保留；出流C=2、入流C=3精確，兩反轉gross水入/出5.96215e-5/4.85800e-5及5.86699e-5/4.74051e-5m3，兩全乾初態終4/8正水格、C=3不變（非岸線驗證），max CFL .01069365。三science一致，36歷史回歸PASS，原全濕與封閉乾濕輸出blob完全一致，7檔本地/遠端匹配。外ghost快取20雙步窗口7配對4勝、median .99093、traced峰1747392→1659448，計時收益不穩健，保留可選而非預設，不宣稱加速。下一步接既有序列床/孔隙/乾沉積與開邊界，測實際地形改變/反轉/同態固定床對照；本輪固定床、無孔隙反饋、外部水位為規定非有限外庫、非海洋或特徵輻射、同步ratio1。保留R03/W04流量/斜向FAIL與局部橫流、R01動量/活躍PDE、T07分母、fan8 remap、M268外部閉合FAIL、原4ms超時及完整/獨立驗證缺口。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R03 均勻/混合/原W04高階同支撐對照（準確性仍FAIL，轉開邊界）
固定研究提交 [c025ec5d23ce](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c025ec5d23ceb8b068d8eecf0c8266ac8b8af5df)，分支 dev/m1-r03-interface-diagnosis，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c025ec5d23ceb8b068d8eecf0c8266ac8b8af5df/docs/r03_interface_diagnosis_review.md)。同Ritter封閉10×1m、H=.05m、dt1/256s，.5/.25m父欄，原E018共用核另全粗同步診斷，原混合API不變；uniform/fan8各exact/binary64，W04 adaptive MUSCL RK2鏡像雙域周期。10軌跡2560步、RK2另512 stage/案，495616精確局部檢查及8終點水/動量閉合，浮點指標差約1e-15。1s軸L1：.5m uniform/fan8/RK2 52.98/29.13/37.79%，.25m 35.50/25.55/18.44%，最細均FAIL15%；fan8同父欄改善但格數不同，不能單獨歸因或等成本；.25m .5s RK2 37.78%比fan8 28.90%差。fan8欄平均橫流零但局部絕對橫流/解析軸流.5m .5/1s 6.518/2.194%，.25m 2.191/.713%，保留防抵消；最細fan8 1s初細化兩欄內/外誤差3.216/22.339百分點，非僅界面。原W04/Ritter/斜向未通過、無新斜向或修復測試；原尾水未截。13回歸PASS、中間fan重跑一致，5檔blob與本地匹配，傳輸一字誤差由hash抓出修正。欄面積分母預建投影20次/側、7/7勝、median .53778、traced峰61124→58716（排除預建），可選診斷優化非求解器。下一步轉隔離R02開放水/沙/動量邊界帳本，沿M268指定水位，不宣稱真海岸/特徵輻射；保留fan8橫流重構、R01動量、T07分母、fan8 remap及外部閉合FAIL與4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R03/R08 混合網格Ritter解析對照（準確性篩檢FAIL）
固定研究提交 [719cc4bd436f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/719cc4bd436f29d90c3fddab1c0dc47474bb2c91)，分支 dev/m1-r03-ritter-mixed，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/719cc4bd436f29d90c3fddab1c0dc47474bb2c91/docs/r03_ritter_mixed_review.md)。原T01/T04/E018同步ratio1與W04獨立解析平均，不改求解器，10×1m封閉軸向平床，H=.05m/T=1s，1/.5/.25m父格、初斷面兩欄fan8、24/68/216格、共同dt1/256s，另.5m dt1/512s。1280步、454656局部精確分量、8輸出水及動量帳本閉合，max CFL .15649。父欄同支撐（非逐三角形精度），1s水深L1 2.4044/2.2084/1.9063%，流量向量27.6107/29.1331/25.5547%，最細15%與strict shrink診斷FAIL，時間減半向量29.2476%未改善。1%H門檻最細.5/1s不匹配長度.25/0m<=2dx僅診斷；所有正水量最遠欄達10m、解析1s前緣6.400714m，最細14尾欄4.02639e-5m3保留，非物理濕潤。13回歸PASS、中間案例重跑一致、7檔blob核對。預建欄索引診斷投影7/7勝、median .70399、traced峰72852→58724（排除預建成本），可選重複診斷，不改引擎。下一步相同支撐隔離均勻T04/fan8/原W04高階、局部及橫向誤差、方向與界面擴散；有具體假設才研究保正重構/壓力限流，不反覆縮dt或暗截尾；否則轉R02開邊界帳本。R02 ISOLATED_RESEARCH_ONLY；原W04/T04/Ritter/斜向、外部閉合FAIL、T07分母/R01動量/原4ms超時與M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R02-04 封閉同步乾濕、有限孔隙與乾沉積（局部；極淺復濕不作物理驗證）
固定研究提交 [325345e0a87a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/325345e0a87a84344f4e359148d874f49ac1f663)，分支 dev/m1-r02-wetdry-closed，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/325345e0a87a84344f4e359148d874f49ac1f663/docs/r02_wetdry_closed_review.md)。沿T04/E018/T06/M216及M268乾沉積政策，選用同步ratio1前緣（非粗細分時准入），原全濕預設完整science一致。乾/不支援極淺侵蝕明示停用、原沉降保留，孔隙有限吸水/比例動量、完全乾燥殘沙由原T06轉床、一次重算容量不再吸水。兩mask×三合成初態各1ms，12窗口24微步、1584局部水力分量+48全域精確閉合，35濕轉乾（33有殘沙沉積，2無沙混合目標），33乾沉積共9.165715e-7kg，4乾轉正水量：2初始乾格終深.27652/.41451mm；另2先乾後濕僅2.917e-12/4.375e-12m，僅算術正值不得視為物理岸線證據。33乾/41不支援極淺source、68未飽和觀測；2乾障靜水最大分量差2.94844e-19，乾格精確零；2手算控制/3拒絕、36回歸PASS、三science一致、6檔blob匹配。省略10/12重算替代方案配對median1.02389、2/7勝、traced峰1653744→1687048，NOT_ADOPTED預設，保留可選及原快取。下一步優先R03/R08/W04乾濕有意義水深/前緣位置與解析對照，接開邊界帳本；不把近零當岸線、不暗截斷，先保守水/動量及子格濕分率再考慮分時。無開邊界/新限流/乾濕空間準確/長期/獨立驗證，保留R01動量、T07分母、fan8 remap、外部閉合FAIL與原4ms超時。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R02-03 非平床水力、侵蝕沉積與孔隙水序列回饋（隔離局部閉環）
固定研究提交 [2545f4a2fb27](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/2545f4a2fb27a83181acfcdb90bc3ffb109733da)，分支 dev/m1-r02-nonflat-feedback，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2545f4a2fb27a83181acfcdb90bc3ffb109733da/docs/r02_nonflat_feedback_review.md)。前次中斷僅協議已上傳，本次四封存核對及選擇性原生復原重跑，非冒認失落本地資料。重用T04既有mixed_hydrostatic rates/W02/T02、E018共同更新核（平床API/收據不變，非平床另雙側動量）、T06 source、M204/M216。地形及孔隙庫存真正帶入後窗，孔隙釋水零水平動量、吸水帶走開步比例動量，水/沙共享面、牆與床壓力分帳。兩mask×四適配初態各1ms，32動床+32固定床對照步、16窗口、264收據，198淨升/吸水、66淨降/釋水，2112局部水力分量+64累計全域精確閉合；8組相同後窗初態僅換床高即可改變通量收據。2非平床固定靜水最大分量差2.9571e-19，6平床與舊版完整歷史相同，52選定原回歸PASS，2製造孔隙控制/3拒絕，兩輸出位元一致，6檔blob吻合。32幾何快照528格快取7/7勝、median .63795、traced峰293216→263260，16完整窗口快取/無快取一致，保留候選快取、非整體求解器加速。薄床組本次淨沉積非耗盡；地表乾燥/不支援狀態拒絕；飽和瞬時局部閉合、非Darcy，無完整能量/熵、底載、分層、動態fan8 remap或外部校準。下一步重用M268 wetdry/open與T04/W04做乾濕准入及有限孔隙水/乾沉積，保留長期分母T07、R01動量/活躍PDE及原4ms超時與外部閉合FAIL。R02 ISOLATED_RESEARCH_ONLY；M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播和正式狀態不變。

## 2026-12-14｜R02-02 精確Exner體積及有限孔隙水帳本（隔離診斷）
固定研究提交 [4eedb512531f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/4eedb512531f30c406ee242a58fbd0af47a8d2d6)，分支 dev/m1-r02-exner-volume，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/4eedb512531f30c406ee242a58fbd0af47a8d2d6/docs/r02_exner_volume_review.md)。M204抽共用bulk_pore、M216抽local_capacity_exchange，原整數接口仍共用；核對M268 Exner既有工作，不重造。示例粒密度2650/孔隙21/53維持原T06乾體積密度1600，實際收據精確固/孔/總體積、局部(D-E)/(1600A)床高及原T06一致、床+懸沙粒體積閉合。兩mask×4原初態各1ms，32微步、16窗口、264實際床沙收據、三種開步飽和度792獨立孔隙診斷、48全域水體積精確閉合；769填充、23釋放、實際診斷無未飽和，另製造有限供水未飽和/侵蝕釋水/幾何三控制及4拒絕。最大單格單窗升1.24997e-8m、降9.51076e-11m；兩輸出位元一致、25 M204/M216/T06/E017/E018回歸PASS。7檔blob同本地。264收據半飽和診斷快取7/7勝、median .89242、traced峰1164700→1194396，保留候選快取、非求解器加速。孔隙與表水僅逐窗獨立反事實，未序列攜帶、未接動量或水力；示例非校準。下一步重用T04/M268非平床靜水平衡及有限孔隙水/動量帳本，明示開步水量，固定床對照及非平床靜水/有限供水測試，禁止直接將變床送入平床E018。T07分母、原4ms超時、R01動量/活躍PDE、fan8 remap、乾濕、分層/粒徑/外部閉合FAIL與完整/獨立驗證保留。R02 ISOLATED_RESEARCH_ONLY，原M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R02/T07 精確大整數GCD加速（離線可選；2ms候選完成、原版超時）
固定研究提交 [f143302f78c9](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/f143302f78c9aa424fc8829184fa7aba6e5edeb9)，分支 dev/m1-r02-t07-exact-gcd，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/f143302f78c9aa424fc8829184fa7aba6e5edeb9/docs/r02_t07_exact_gcd_review.md)。核對上一輪已上傳，沿原T06/E018/R02及M98/M100，Linux libgmp ctypes僅離線單線程scoped math.gcd，兩整數均>=4096bits才走GMP，未改物理/精度/預設；缺libgmp需手選原路徑。600整數控制、兩次原版/候選強流mask B finest 1ms完整精確庫存與同runtime收據pickle摘要一致，3519大GCD呼叫，62258分母bits不變。首對2.455→1.413s（原含捕獲），反序原2.502/候選1.532s；96實際呼叫7配對全勝，median .72825，Python traced峰36404→49038（不含GMP native heap）。候選單案例2ms/32微步/16窗口8.976s完成，分母141027 bits；同12s原版exit124，2ms完整原版等價未核實，原4ms全研究超時保留。17回歸PASS，前45保留未重跑、兩ACSCS未重跑。5新檔+2依賴blob同本地。保留離線工具，不採runtime或全域patch，分母長期增長仍阻塞。下一步隔離R02床體積/孔隙率/Exner優先重用M204/M268，另T07有界餘數/共享表示必須明示誤差、保留精確原參考，不暗截斷；床水反饋、R01動量/活躍PDE、fan8 remap、乾濕、外部閉合FAIL保留。R02 ISOLATED_RESEARCH_ONLY，M1/Astra/M34/LATEST/main/runtime/CSV/root及1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R02-01 原T06床沙交換與E018接通（隔離短測；T07分母成本阻塞）
固定研究提交 [17470ba23aa2](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/17470ba23aa2d5591ac86e34807398d67030c020)，分支 dev/m1-r02-bed-exchange，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/17470ba23aa2d5591ac86e34807398d67030c020/docs/r02_bed_exchange_review.md)。M34封存outer SHA256吻合，269缺Python檔逐內manifest驗且不覆寫，原natural/rate_sediment/micro_world_map pins吻合；原四廣回歸阻塞解除，T01/T02/T03/T06等45 PASS、T05/E017/E018 17 PASS；兩ACSCS未重跑，非完整/獨立環境。直接重用M97 T06 stress/Column/local_source IMEX與E018原生雙步，後置交換，精確庫存續跑、不重扣，不啟用R01補償。原4ms兩次超時、streaming不支援，無部分結果冒充，另事前固定1ms補充：兩mask×4初態×3dt，共24軌跡、224步、112窗口、1848局部交換、924侵蝕、1848沉積、228床耗盡、448水/兩動量/固體精確全域閉合、16床/懸沙L1對細步不增（非獨立真值）；20步離散沉降精確、13薄床控制、3拒絕；兩報告位元一致，5程式/結果blob同本地。最細強流懸沙分母62258 bits，T07瓶頸，禁止暗截斷。288格局部源快取靜水/強流median .83629/.91718，7/7及5/7勝、traced峰下降、輸出等價，保留快取，非求解器加速。下一步T07精確分母/共享表示或有界餘數候選對原參考，並重用M204/M268孔隙/體積/Exner隔離研究；床高目前僅診斷、未回饋平床水力。M268外部閉合FAIL保留，不盲用多粒徑/底載；R01動量/活躍PDE、fan8 remap、乾濕與外部驗證待。R02 ISOLATED_RESEARCH_ONLY，原M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R01 活躍限幅整合控制、補償範圍反例（轉隔離R02研究）
固定研究提交 [070f17b32b79](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/070f17b32b790db4bc384acfab3c537d6f959275)，分支 dev/m1-r01-coupled-active，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/070f17b32b790db4bc384acfab3c537d6f959275/docs/r01_coupled_active_review.md)。沿原R01/E018/共享T01，製造精確收據整合cap alpha=4/5及0、1不可行gross baseline拒絕；零淨差仍有雙向gross差（水各2m3、沙各4kg），保留診斷，不視同零誤差，非PDE活躍限幅證明。兩mask原moving 2ms/較強流4ms、mixed及all-interior，720原生步、48候選回饋窗口、192精確全域閉合含牆動量、48均濃度C=2不變、0總機械能增加窗口（非熵證明），實際物理alpha全1。強流兩組mixed四量L1改善；全面內面雖水量改善，但兩原moving橫向動量均惡化，原mask B反例重現，牆面保留low，不能單因歸因，all-interior NOT_ADOPTED。cap等價免除不必要有理數除法，5600捕獲重複呼叫、120活躍、9配對7勝、median .85734、traced峰320124→320016，計時有雜訊，非求解器加速；17回歸PASS、前輪science一致、兩新報告位元一致、5程式/結果blob同本地。兩ACSCS及四廣回歸缺依賴未重跑。下一步隔離R02床沙/侵蝕沉積，先核對T06/M0R既有剪應力與床沙模型，維持水沙床精確守恆；不再重複擴大固定被動通量，保留R01動量/壓力/能量、真PDE活躍限幅、fan8動態remap、乾濕及獨立物理驗證阻塞。R02未啟用，原M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R01 水沙動量共用補償與原生回饋（局部，橫向動量反例保留）
固定研究提交 [a3d4b48bf5e1](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/a3d4b48bf5e16c0fa593249872831f075264d525)，分支 dev/m1-r01-coupled-window，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a3d4b48bf5e16c0fa593249872831f075264d525/docs/r01_coupled_window_review.md)。原T01/T03/E018/R01共支撐，按原1ng門檻選條帶，同一精確alpha混合水/兩動量/懸沙向量及水沙雙向gross，不重扣；濃度極值/水正性/供體預算、牆面動量收據。6案例各4×0.5ms，480原生步含獨立低/細同方案參考，24候選更新、18次後續由前次候選狀態續跑，116選中條帶、96全域精確閉合，16均濃度窗口（含原8 moving反例）C=2kg/m3精確不變。4非rest水沙終態L1改善，第二mask moving橫向動量L1 2.09555e-8→2.55263e-8（約+21.81%），反例保留。所有物理alpha=1，僅4標量cap控制，未驗活躍限幅或能量/熵/時序供體。融合收據累積288格528面，9/9勝、median .54855、traced峰565760→426384，採用候選預設，48物理log等價、兩最終輸出位元一致、5程式/結果blob吻合，非整體求解器加速。17回歸PASS；合併另2 ACSCS本地檔缺失載入失敗、前4廣回歸阻塞保留，非完整/獨立環境。下一步活躍限幅整合控制、較長/較強流與動量/壓力/能量一致性，不盲調門檻；無新收益可轉隔離R02床沙研究而不啟用。fan8 remap/乾濕/外部驗證待。R02 NOT_ACTIVATED，M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R01 雙向精確ACSCS限幅（局部原生反事實，水沙一致性阻塞）
固定研究提交 [a6ac2fc0d32d](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/a6ac2fc0d32d49491e0cb42f44621d924bb765d1)，分支 dev/m1-r01-signed-exact-limiter，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a6ac2fc0d32d49491e0cb42f44621d924bb765d1/docs/r01_signed_exact_limiter_review.md)。原ACSCS共用整數/精確Fraction ng核、原1ng門檻，T01/T03/E018同支撐雙方向gross及全部低階內面供體預算、T05餘數；不重扣。6案例各4窗口、同窗口初態250000ns×2與62500ns×8，240原生步、384混合方向通道、116已補、80未補、4反向淨對、精確零殘差；4製造控制/4拒絕/400隨機分數/1000舊整數核完全一致/17回歸PASS，最終兩報告位元一致。4非rest庫存L1較同方案細步比較改善，rest不變，無候選回饋。**反例：原水沙濃度2kg/m3精確均勻，泥沙單獨補償破壞moving 8/8窗口一致性，累積逐格絕對質量缺陷52446.4468、64827.3692ng，禁止啟用泥沙單獨候選**。288格960方向適配器索引/掃描median .76690、9/9勝、traced峰324072→333376 bytes，保留索引預設，非求解器加速。6程式/結果blob同本地。下一步水沙共享通量/供體濃度、動量一致性、非負與常濃度原則及真正回饋軌跡，再評估R02；床沙、乾濕、fan8 remap、獨立物理待。四廣回歸缺依賴未重跑、非完整環境、無獨立主機。R02未啟用，原M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R01 同時空支撐原生通量比較（雙條帶、三時間解析度）
固定研究提交 [9f5b1f6d2746](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/9f5b1f6d2746749d83127ed7e7292f11e3e1e415)，分支 dev/m1-r01-matched-flux，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/9f5b1f6d2746749d83127ed7e7292f11e3e1e415/docs/r01_matched_flux_review.md)。沿T01/T03/E018/T05及既有audit，不造第二求解器/帳本；fan8-v1拓撲、epoch、絕對ns、各細條帶實際端點與方向，精確gross正負及signed net餘數。2 masks×3 profiles，各同初態/同網格2ms、250000/125000/62500ns，336步、384配對（192支撐各兩比較），全部含分數ng差；5反向淨值對（低階正值近1e-13ng，較細負值.001374–787.703ng，非大幅物理反轉證明），6配對有雙向gross，6拒絕，四extensive逐格精確閉合。12聚合誤差對較細同方案reference不增，非獨立真值或高階空間收斂；兩報告位元一致。17回歸PASS、前輪雙條帶science一致；四缺micro_world_map模組阻塞保留未重跑，直接Git DNS失敗，非完整復原。648格/528 strips配對索引/掃描median .64902、7/7勝、traced峰986478→973384 bytes，保留索引預設，非求解器加速。五新檔及六依賴blob同本地。下一步泛化既有ACSCS v0/v1至signed逐條帶、T05精確餘數、供體gross預算及競爭限幅；先可控實驗比較，不重扣已施加通量，保留未補差額。R02尚未啟用，fan8動態重映射、床沙/水回饋、乾濕、外部驗證待。原M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R01 共享T01真正雙條帶粗細接口（原生局部驗證）
固定研究提交 [8c6b06a0e0c9](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/8c6b06a0e0c9f618b828b1bd6c1732c44c57b46e)，分支 dev/m1-r01-multistrip-t01，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8c6b06a0e0c9f618b828b1bd6c1732c44c57b46e/docs/r01_multistrip_t01_review.md)。沿原T01四中心三角形選擇性八三角細化、粗面插共享中點，T03共用面建構、原T02/E018求解不改；500/501mm所有62非平凡mask各一輪及兩8x8，共126幾何、7046邊、562雙條帶粗面，精確面積/方向/拓撲通過；3拒絕。6原生案例各2ms、48步、384混合收據（358水非零）、96雙條帶雙時步窗口（37含反向gross）、3397原精確/狀態檢查、6分段log/state一致、兩報告逐位元一致。原17回歸PASS；較廣四模組因缺src.micro_world_map載入失敗保留，非全回歸，直接Git DNS仍失敗；上一輪跨拓撲摘要重跑一致。648格建構索引/掃描median .46357，6/7勝，traced峰293868→183148 bytes，保留新幾何索引預設，樣本有雜訊，非求解器加速。6程式/結果Git blob同本地。新八子格/t身份不可與舊四子格混用；未接八子格E017 remap、跨拓撲續跑或R02，無獨立低/高通量對。下一步同時空支撐的低/高通量、方向與原T05餘數/限幅；需顯式網格pattern/version才能接動態重映射，補原生完整依賴。原M1/Astra/M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播及正式狀態不變。

## 2026-12-14｜R01 原生E017→E018跨拓撲續跑（局部閉環）
固定研究提交 [9b2547e7d1c1](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/9b2547e7d1c17a16f831bf0c1e77d9df94927917)，分支 dev/m1-r01-topology-continuation，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/9b2547e7d1c17a16f831bf0c1e77d9df94927917/docs/r01_topology_continuation_review.md)。沿上一輪選擇性復原原生環境，重用原E018求解循環及E017/T05，新增精確extensive重啟入口；原求解器6組完整log/state一致、原3測試PASS。2 masks×3 profiles，各1ms前+1ms後，6次細化、48步（24細化後）、90混合窗口，逐格水/兩動量/泥沙精確帳、24全域閉合零殘差含壁面收據；6組同拓撲分段與連續完全一致，18過期token拒絕（局部記憶體，非持久去重），新epoch及絕對ns連續。78個格子比較發現浮點水深回轉不精確，保留原精確庫存。兩次報告位元一致、6程式/結果blob等原生。稽核index優化7組中2勝，median 1.0402、traced峰2692→7960 bytes，NOT_ADOPTED，保留scan，無求解器加速聲稱。單層中心三角細化、全濕平床、被動泥沙、2ms短測；無持久世界權威、跨機或正式驗收。下一步共同T01真多條帶接口，對同支撐低/高通量、方向變化與限幅後接R02；多次細化/粗化及持久身份可另補，不阻塞獨立研究。原M1/Astra、M34/LATEST/main/runtime/CSV/root、1s/10%/strict shrink/獨立全重播不變。跨系列共用原則繼續適用。

## 2026-12-14｜跨系列共用原則（使用者批准）與R01原生E018→E017橋接
**不同研究系列應當相互提供成果，而不是彼此獨立、重複建造。** 適用全專案；隔離研究、共用成熟功能、固定依賴版本、統一所有權與守恆、保留對照及失敗，不另造權威或重複扣帳。[正式長期原則](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/180424270777679b7632396f4886af732bd0edd8/docs/cross_series_reuse_policy.md)。
固定研究提交 [180424270777](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/180424270777679b7632396f4886af732bd0edd8)，分支 dev/m1-r01-cross-series-bridge，[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/180424270777679b7632396f4886af732bd0edd8/docs/r01_e018_bridge_review.md)。原生Git DNS仍失敗，改由M226/M266/M267封存選擇復原586個Python檔逐一SHA256驗，16實際依賴與M267及候選Git blob同；原3測試通過。直接重用T01/T02/T03/T06、E018精確收據、T05 Stock及E017 remap；720原生物理步，2208混合通量窗口、824含反方向通量、2196非整數淨ng，逐格泥沙精確閉合；24次E017額外細化、216庫存整數/餘數/精確值檢查、4拒絕，兩最終報告逐位元組一致。3新增程式/結果Git blob同本地。不重複施加已更新通量。局部單層固定全濕平床、無獨立低/高階對、真多條帶、持久去重、碳/床沙及跨拓撲後續物理待；無速度聲稱，R02未啟用。下一步接E017細化後原生E018新epoch時間延續與舊拓撲失效，再共享T01多條帶、共支撐比較及ACSCS限幅。保留原M1/Astra、M34/LATEST/main/runtime/CSV/root及10%/strict shrink/獨立全重播與正式狀態不變。

## 2026-12-14｜R01 ACSCS-03 原E018接口預檢（非物理重播）
固定提交 [4f1e0eb9bd2f](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/4f1e0eb9bd2f5b2e72ef10539aacb7f376a690ac)，分支 dev/m1-r01-e018-adapter-preflight。[預註冊](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/4f1e0eb9bd2f5b2e72ef10539aacb7f376a690ac/docs/m1_r01_e018_adapter_protocol.md)、[結果](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/4f1e0eb9bd2f5b2e72ef10539aacb7f376a690ac/validation/m1_r01_e018_preflight.json)。重讀原R01、M267 E018及AMReX FluxRegister；原混合網格是四中心三角形，不是真正粗面多細條帶。獨立JS幾何翻譯原兩mask：9/12格、21/25面、3/5混合面全部整粗面、26內面對向一致。製造有理數ng反向例2/3+2/3−1/3=1ng，逐筆截斷0ng；保留分數餘數且區分正負總量。原E018帶符號Fraction kg且shadow stock每步已提交，不可再扣細通量；v1非負整數ng不能直接無損轉接。原生git DNS失敗，未復原完整工程/未重播物理，非E018正式驗收，無效能宣稱。下一步從固定M267原生源及真實收據做方向、實體面/epoch與有理數轉接稽核，另測真正空間分割及流向反轉；只有獨立同支撐低/高階差值才允許補償，R02待。原M1/Astra線、M34/LATEST/main/runtime/CSV/root及正式狀態不變。R01–R22路線見下一節。

## 2026-12-14｜文獻先行R01–R22路線與ACSCS v1同時空通量登錄
固定提交 [747acd528930](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/747acd528930b0952e793c6dca11e37ef2ae37ff)，分支 dev/m1-acscs-v1-research-roadmap。使用者批准有用才採用，前人不足再有依據地數值補償；[22項選擇性研究路線](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/747acd528930b0952e793c6dca11e37ef2ae37ff/docs/literature_first_research_roadmap.md)，逐項先文獻/既有工程/預註冊/基線與候選/獨立證據，失敗保留可轉向。R01重用既有M267 E018及M61背景，不重造。v1同時空固定2D面mm/ns、quantity/epoch、預期strip/owner、完整不重疊時段及唯一receipt ID，整數ng已積分不可再乘權重，接原v0限幅並顯示unresolved。15測試兩次PASS且數值輸出一致（7新8舊），500隨機tilings/18263收據，製造解384ng，低階200/384/500→384，修正+184/0/−116，限幅控制250ng且未補134ng，固體殘差0；拒絕不完整/重複/錯時空/身份。三檔Git blob同原生。僅固定支撐局部候選；真幾何/方向/拓撲/持久去重、流向反轉、多粒徑與耦合待，不是正式E018或M1。下一步R01既有混合網格實際收據適配、再R02耦合；R03/GCI、R08/R09適時配套。原M1/Astra另線不動，原1s/10%/strict shrink/獨立全重播保留，M34/LATEST/main/runtime/CSV/root及正式狀態不變。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/747acd528930b0952e793c6dca11e37ef2ae37ff/docs/m1_acscs_v1_review.md)。

## 2026-12-14｜ACSCS v0 獨立候選（非原始M1續跑；文獻先行）
使用者批准自適應泥沙守恆補償系統，並要求主動查閱既有成熟方法。固定提交 [1d40dad4d20b](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/1d40dad4d20b0dc77cd6c618865e1193306f7508)，分支 dev/m1-acscs-v0。新數值機制先查論文、現有科學實作與已知失敗/驗證、核對既有工程避免重複，依適用範圍改良而非盲目重造。參考Berger–Colella AMR/reflux、AMReX FluxRegister、Zalesak限幅通量、TU Delft次網格地形。v0實作整數ng共用通量收據、正負補償、同時庫存限幅/非負/上界/原供體總支出，固定1ng門檻、排序確定性；8測試兩次PASS且數據一致，1000隨機圖、12解析被動輸運運行水流固定；smooth MAE降低79.40/88.72/94.06%，pulse降低38.45/43.53/48.53%，固體殘差0。非M1出口收斂數據，非真實地形/AMR、同支撐由caller保證、未接耦合侵蝕/沉積、無效能宣稱。下一步先嚴格時空通量匹配與粗細同步，後接水/床沙/懸沙/地形回饋與獨立驗證；另候選由原始genesis重跑M1，原10%/strict shrink及正式完整重播不降。原M1續跑與Astra另線不改、不宣稱其回報已獨立驗證，原歷史失敗及M34/LATEST/main/runtime/CSV/root/正式狀態保留。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1d40dad4d20b0dc77cd6c618865e1193306f7508/docs/m1_acscs_v0_review.md)。

## 2026-12-14｜M1 第三步續：已驗證分段機制推進物理至610/360/250ms
固定提交 [507eb74255e9](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/507eb74255e9cd42bc236c6e88304e6e4b14cc10)，分支 dev/m1-coast-staged-continuation。v4+staged v1 delta實際復原27檔、DB/source pins一致；不改物理。粗600→610ms原direct、中350→360ms及細220→250ms沿既有staged，新增50步總1220；細240ms提交後工具超時、另讀庫核對全state/receipt/chain/舊prefix吻合；所有程序停止。三DB結構/chain/outbox/舊journal prefix核對，水固0ng、無新CFL/物理拒絕；累積物理重播prefix330/150/170ms不變。共同250ms出口51.817563258404/143.270208107209/295.969093621647kg，51.5928%、strict shrink false，1s未判定。新備份引擎/M1_coast_candidate_staged_continuation_DELTA_20261214.zip 3338936bytes SHA256 83c536406b6f5953696d63197b63a5943003ccfb0cb577e95d75537be267defc，須v4基礎ZIP與staged v1 delta復原的R7/run三DB，實際復原32檔完全吻合且Library存入/重取cmp通過。新v6與delta工具Git blob吻合。下一步復原R8/final後續至1s，避免重試失敗的細格direct/過度並行；正式全replay及10%原門檻不降，M34/LATEST/main/runtime/CSV/root/正式狀態不變。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/507eb74255e9cd42bc236c6e88304e6e4b14cc10/docs/m1_coast_staged_continuation_review.md)。

## 2026-12-14｜M1 第三步續：原子交易分段暫存v1、實際中斷恢復與增量備份
固定提交 [3f68844c059e](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/3f68844c059ef07941fd51854c39409a93b48d6d)，分支 dev/m1-coast-staged-transaction-v1。原16payload v4全驗，串流長程序環境不支援。原CFL/trial/physics不改，外部精確pin暫存、fsync、完整10ms才fresh copy原World.execute研究提交。粗590→600ms分4+6步與原d.apply狀態/收據精確；3拒絕控制。細200→210ms三程序3+4+3步、原未分段d.apply再跑全state/receipt/chain精確；210→220ms實際故意exit87於212ms暫存、210ms DB字節不變、再4+4步完整提交。中330→350ms原v5方式。現600/350/220ms、新50步、總1170、水固0ng，舊journal prefix及結構/chain/outbox吻合；累積物理prefix330/150/170ms不變（非連續額外對照另列）。共同220ms出口32.330994200687/93.470228557125/205.574184506481kg，54.5321%、strict shrink false，1s未判定。完整本地27.69MB ZIP Library配額拒絕；無刪檔。增量備份引擎/M1_coast_candidate_staged_v1_DELTA_20261214.zip 3058518bytes SHA256 749a2b050c7ddf506a1f585a1b7400ce58bc575706f7ad7fc48829892c597ca2，須v4基礎ZIP SHA256 61aa615de79978b18aa770eda4eefd1559df32f71c68e9968859a59b7323c3b1；實際復原27檔含4DB逐位元組吻合，Library存入/重取cmp成功。三新程式Git blob等原生。下一步delta復原後600/350/220ms續跑，優先計算而非反覆研究暫存；正式獨立全replay及10%不降。M34/LATEST/main/runtime/CSV/root/正式狀態不變。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/3f68844c059ef07941fd51854c39409a93b48d6d/docs/m1_coast_staged_transaction_v1_review.md)。

## 2026-12-14｜M1 第三步續：雙流程v4（細格交易時間瓶頸）
固定提交 [79d4eca13ff3](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/79d4eca13ff30da74c40362e3c3fc9321af83e18)，分支 dev/m1-coast-research-resume-v4。上一輪v3報告/交接完成，原19 payload全驗。新570/320/200→590/330/200ms新增30步總1120，水固0ng，三DB讀唯核對SQLite/chain/outbox/head/舊journal prefix吻合；物理prefix330/150/170ms不變。並行短預算exit124，開庫2.91/6.67/13.89s；細格獨立重試開庫7.02s仍exit124且DB與200ms原件完全相同；無新物理拒絕。共同200ms差56.5576%不變，1s未判定。備份引擎/M1_coast_candidate_research_v4_20261214.zip 18486628bytes SHA256 61aa615de79978b18aa770eda4eefd1559df32f71c68e9968859a59b7323c3b1，16 payload與Library副本cmp吻合。v4程式Git blob等原生。下一步不重複同一超時，另預註冊10ms原子交易內步分段暫存與等價/中斷測試（未正式提交不計進度），或可用更長原生執行；保留正式獨立全replay及10%門檻。不調參，M34/LATEST/main/runtime/CSV/root及正式狀態不變。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/79d4eca13ff30da74c40362e3c3fc9321af83e18/docs/m1_coast_research_resume_v4_review.md)。

## 2026-12-14｜M1 第三步續：雙流程v3（使用者同意；局部運算）
固定提交 [04fc16c5e03e](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/04fc16c5e03efb712786e91a05a857042b1caae2)，分支 dev/m1-coast-research-resume-v3。上輪530/300/180→570/320/200ms新增80步總1090，水固0ng；研究開庫精確外部pin+結構/chain/庫存檢查，不是物理重播，四拒絕控制。獨立累積物理prefix330/150/170ms，fine160→170實跑10步吻合、續180中斷。200ms共同出口22.493431693469/67.265729477453/154.838744092580kg，相對56.5576%、strict shrink false，非1s門檻。新備份引擎/M1_coast_candidate_research_v3_20261214.zip 15688634bytes SHA256 bc7134dc6e0868d1143d17767ff737712aae3e4544826a8e3f7e3d392201db75，本輪重新驗19payload/Library副本；三DB pins見報告。下一步沿雙流程續至1s、獨立完整驗收保留，不調參，不混淆執行與重播。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/04fc16c5e03efb712786e91a05a857042b1caae2/docs/m1_coast_research_resume_v3_review.md)。

## 2026-12-14｜M1 第三步續：中斷後找回160ms驗證與180ms實跑
固定提交 [c7984becfd23](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c7984becfd234fba6eecd19a9007c85789cbab0e)，分支 `dev/m1-coast-cumulative-v2`。原中斷實際已完成fine130→160ms三命令30步全物理重播，proof SHA256 1d596e75f40c0a1a8eaf2f2488b1e9b89a3c9f6277c627da32da4d5f30a95026；後續精確pin研究開庫三拒絕控制、160→180ms新增20步水固0、無拒絕，末DB SHA256 8daf0bc50b6d9a9ff40e0482dd57c09880d5258936b606f4432e15206d1cbf51，粗中530/300ms不變，共1010步。180ms共同出口14.893093199259/46.267704495738/112.241448992693kg，58.7784%且strict shrink false，非1s門檻。新增備份引擎/M1_coast_candidate_cumulative_v2_20261214.zip 13813843bytes SHA256 ae44ec80f5f6be32c7f36c7b6c13561b0f75107b661f2fbb4447ac21af6f7820，17payload及Library roundtrip本輪重新驗證。兩程式Git blob同本地。180ms新段待物理重播；原正式獨立完整replay不降，下一步累積prefix/分段證明可重用工程，原物理/門檻/正式狀態不變。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c7984becfd234fba6eecd19a9007c85789cbab0e/docs/m1_coast_cumulative_v2_review.md)。

## 2026-12-14｜M1 第三步續：分段物理重播及細格續跑（未完成）
固定提交 [c1bb9b0c2154](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c1bb9b0c215489a22e6635702472bc19aa6ad172)，分支 `dev/m1-coast-gate-continuation`。原16payload備份全驗，115s並行full replay工具中斷、無新增命令/完成訊息、三DB未變。另先事前固定分段協定，fine原50ms已驗anchor ZIP 18d10bad89ed76931c5ff3a9f3ce9d97b692d7bdeddc03e2d22503cd8e6e4f40，prefix精確、50→130ms實際重播8命令80步，全部收據/chain/末state精確，certificate SHA256 98531ef40077b2e66b1d4cce5d1a15e7096aad495c01b0c909655f70a795a112，6拒絕控制PASS；累積非新獨立genesis replay。另事前固定單一精確pin研究開庫、fresh copy、原World.execute不變，3開庫拒絕控制PASS、細130→160ms新增30步水固0、無CFL重試/拒絕，末DB SHA256 aa939c47409c66d924dc9258c3b41acf0add0c4f97f21435f9b55d00aa32a106。粗中530/300ms不變；總990步232200水面527762固列，末結構/chain/outbox驗，新增30步物理重播待做。160ms共同出口9.258970007809/30.058777931193/77.515430612736kg，61.2222%、strict shrink false，暫態負面，非1s門檻。新29payload備份18625880bytes SHA256 5a138d22eb2e722aea2db9e9669bfcc938bad50f2ad0dda77d17d3627d16d8b5，使用者檔案庫引擎/M1_coast_candidate_segmented_20261214.zip重取cmp吻合，含三DB、130ms prefix及certificate、raw log、工具；舊anchor ZIP保留。三新程式Git blob同本地，報告及摘要回讀。下一步先固定可重用累積驗證協定（明確信任pin，不盲信checkpoint），補fine130→160及粗中330/150→530/300後續段，續跑同1s；獨立完整replay正式門檻仍必須，不用單一hardcoded opener開其他DB，不調物理/門檻。E017/E018/LC07待，歷史M1 15.7249046% FAIL、Ritter/外部泥沙FAIL、M34/LATEST/main/runtime/根清單/CSV不變，331E/13PLAY NOT_RUN、44前置。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c1bb9b0c215489a22e6635702472bc19aa6ad172/docs/m1_coast_segmented_continuation_review.md)。

## 2026-12-14｜M1 第三步續：原一秒候選續跑及共同時間診斷（未完成）
固定提交 [8c05fe50322a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/8c05fe50322afa55bc8402fd177f0a1dd1ee3583)，分支 `dev/m1-coast-gate-continuation`。原21 payload備份全核對、新目錄恢復、source pins吻合，三原生程序95s預算，原330/150/50ms共530步完整物理replay吻合後續至530/300/130ms，新增380步、總960步207000水面466432固列，水固整數殘差0、最大投影2.5234375ng、外動量9.61e-16，無CFL重試/物理拒絕。程序均已停止。新單次journal掃描工具實際核對SQLite/外鍵/chain/outbox/末state與出口，131共同時間，130ms出口3.852339194538/13.601119378173/39.262733439712kg，相對65.3587%、strict shrink false，負面暫態診斷，非原1s門檻。最終延伸段全物理replay待下一次開庫。fine獨立3步cProfile 2.325s、worker1.423s、project.560s、verify.258s（nested，非加速benchmark），保留先前等價transport，無新solver速度聲稱。新備份16 payload、11251915bytes SHA256 b7b65284f9491855aa15976c972c740bee0514fb0dcbdf6d66df9d5bb1d1f61a，使用者檔案庫引擎/M1_coast_candidate_continuation_20261214.zip重新物化cmp一致，原備份保留，私有DB不公開。下一步新備份驗證續跑同1s，優先細格及較長不中斷預算，完整三因子才以原10%+strict shrink+正出口判定；不略過replay、不調參。E017/E018/LC07待，歷史M1 15.7249046% FAIL、Ritter/外部泥沙FAIL、M34/LATEST/main/runtime/根清單/CSV不變，331E/13PLAY NOT_RUN、44前置。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8c05fe50322afa55bc8402fd177f0a1dd1ee3583/docs/m1_coast_gate_continuation_review.md)。

## 2026-12-14｜M1 第三步：原一秒場景候選首次運行（未完成，收斂未判定）
固定提交 [d1cd790f06c3](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/d1cd790f06c30f2667a6fca484b025b721bfc6a2)，分支 `dev/m1-coast-original-gate-v1`。原schema21、5000→0mm/10ms命令/≤1ms內步、1/2/4與原10%+strict shrink+正出口不改。第一次工具中斷120/90/40ms；固定worker可重用Node傳輸各factor5步+5 raw對照全state/receipt/原輸出精確、真CFL拒後重試一致；重新開庫完整原prefix replay吻合，再25s每程序預算續至330/150/50ms共530步、94800水面205885固列，整數水固殘差0、最大投影2.251953125ng、動量7.425e-16、已提交無CFL重試。不同物理時間出口136.362870839407/23.596640952086/1.040211437848kg均正但不可比較收斂；全1s未完，候選NOT_EVALUATED，歷史15.7249046% FAIL保留。三SQLite結構/外鍵/journal-outbox/狀態摘要全核對，最終延伸段完整物理replay待下一次開庫。21 payload備份4660993bytes SHA256 18d10bad89ed76931c5ff3a9f3ce9d97b692d7bdeddc03e2d22503cd8e6e4f40，使用者檔案庫引擎/M1_coast_candidate_partial_20261214.zip重新物化cmp吻合，含三實際DB、程式、原始/續跑摘要/日誌與校驗清單；不公開私有檔案庫ID。短配對實測1.388→.236s/1.857→.516s/2.588→1.872s，約5.88/3.60/1.38倍，非整體速度或RSS；細格及全replay成本仍高。4程式Git blob與本地完全一致，結果/報告回讀。下一步從備份核對後續跑原1s，不重新初始；可優化IPC/重播但不跳過驗證或調物理門檻，完整三因子再判定。E017/E018/LC07、外部驗證仍待；M34/LATEST/main/runtime/CSV/根清單不變，331E/13PLAY NOT_RUN、44前置、Ritter/外部泥沙FAIL保留。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/d1cd790f06c30f2667a6fca484b025b721bfc6a2/docs/m1_coast_original_gate_partial_review.md)。

## 2026-12-14｜M1 第二步b續：schema21海岸持久提交及CFL有界控制（局部通過，未啟用）
固定提交 [a838b7bf2a94](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/a838b7bf2a94097e90dffd874315f191234490c0)，分支 `dev/m1-coast-durable-v1`。原schema19/20與海岸物理不改，隔離factor身份/固定設定及genesis、原envelope/SQLite tx、sea_level/step/rotate、lease/key/version、原子內步/完整收據journal/outbox/checkpoint/replay。命令≤10ms、內步≤1ms、CFL.18預估vs kernel.2、只明確CFL診斷縮半最多16嘗試，非CFL整命令回滾。三factor各4持久命令6內步共12命令18步6720水面11115固列，5ms精確、水固殘差0、最大投影2ng、外動量8.33e-17，短程輸運/外排仍全零。9原生tests PASS，含實際前後commit程序死亡、第二內步注入錯誤回滾、篡改及外schema拒絕。獨立構造300m/s開步1ms真CFL拒絕→.5ms直接對照同state/receipt，原state不變；預估579057ns免拒。兩原生science 3679bytes cmp一致 SHA256 9f6c4e59ef850b96df57c7ea8f8fb392478088240731f34c6f3acfdfc8c50c6d，4程式/測試/結果GitHub blob吻合。保留cache345→5、全trace相同，非新整體加速；預估省一次失敗worker但dt不同。單步Node IPC/full replay成本待量測，CFL字串分類受固定worker限制。下一步第三步：固定1s原場景及1/2/4、原10%及strict shrink，零外排不算PASS；分段保留真實失敗與進度，不調參。示例石英/孔隙/雨/海儲槽假設保留。E017/E018/LC07待；原M1 15.7249046% FAIL（本輪全1s未跑）、Ritter/外部泥沙FAIL、M34/LATEST/main/runtime/根清單/CSV不變，331E/13PLAY NOT_RUN、44前置。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a838b7bf2a94097e90dffd874315f191234490c0/docs/m1_coast_durable_review.md)。

## 2026-12-14｜M1 第二步b首段：海岸、降雨與乾濕整數帳本（局部通過，未啟用）
固定提交 [a638241d0456](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/a638241d0456960fbab5643811ab1c61eea329ad)，分支 `dev/m1-authority-coast-v1`。前輪schema20封閉橋接已完整上傳，直接續作。原road_natural factor1/2/4地形、表水/乾床質量、原連通mask，單一.8mm示例石英、孔隙初始海區飽和額外水明列，5000→0mm、海面連通格重設表水/孔隙/q並外排懸浮，離海格保留；降雨10g/m2/s逐格餘數攜帶，原截斷規則有別。實際固定JS二維kernel參數化，海格E/D及海向B停用、外反射牆+內海儲槽，非特徵開邊界；新增乾沉積收據，單材料，純狀態adapter未持久接入。三解析度各5個1ms步，共5600水面8855固體列含零；連通/退出22/88/352，濕潤3/12/48，水固精確守恆，最大投影2ng、外動量殘差1.18e-16。短程E/D/B/T/dry全零、泥沙外排0，不聲稱收斂。獨立構造外排3012471ng及2濕轉乾、乾沉積898549200ng；降雨餘數兩步精確，5拒絕控制未改原state。factor1快取345→5次材料常數、完整trace一致，未測時間/RSS。兩原生Python/Node重播6614bytes一致SHA256 5474945a7dc81a0df031bbb787f96f4fdf68b30b5ba2d896416ef07beb07bc08，4程式/結果blob回讀與原生相同。下一步2b續：持久海岸命令、固定genesis/config、CFL有界內步及重試，再第三步原1s/1,2,4/10%及差距縮小，零出口不得假PASS。原M1 15.7249046% FAIL、Ritter/外部泥沙FAIL保留，M34/LATEST/main/runtime/根清單/CSV不變，331E/13PLAY NOT_RUN、44前置。見[報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a638241d0456960fbab5643811ab1c61eea329ad/docs/m1_authority_coast_review.md)。

## 2026-12-14｜M1 第二步a：原生權威候選橋接（封閉局部通過，未啟用）
固定提交 [3be46a3b5491](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/3be46a3b54917ecb2d2513bb302a460d34caa133)，分支 `dev/m1-authority-bridge-v1`。原schema19/m0_v2/road_natural/材料JS等5來源本地blob吻合parent。schema20隔離legacy/physical SQLite、沿用原canonical/tx/envelope及實際舊dispatch，4舊命令與原schema19 snapshots/effects/state hash全同，禁止跨schema/mode。新worker固定JS SHA256，僅參數化dx及初始孔隙率，實際step2；歷史factor2 10×10 .5m地形/乾床質量、單一.8mm示例石英、初孔隙1-1600/2650、active1/3、飽和孔隙庫存另明列，封閉全濕5.5m stage、無降雨/海邊界，非原M1夾具。Python整數ng水/孔隙/懸浮/分層與浮點q，逐面及E/D/B/T完整收據/開步預算/局部固體庫存、64ng有界投影。16步2.5ms共3520面8960泥沙列含零，整數水/固殘差0、最大單項投影2ng、動量1.05e-15、床高最大.488mm；8靜水步庫存/分層完全不變、q最大4.44e-16。16持久提交/純step/重開重播/checkpoint一致，前後commit子程序中斷、篡改/非法/重複收據拒絕。10新+52歷史選定原生tests PASS，兩次7218bytes science cmp一致，SHA256 9b2d6dd90d45f6f0fdef28bfd3bed6235160d79e295656ecb51f0d05605820d6；5份新增程式/測試/結果GitHub blob與原生吻合。材料常數6080→16次減99.7368%，全trace一致；每步獨立worker，未測耗時RSS。新候選非原權威啟用、無civil/完整inbox/AMR/外部驗證。下一步2b接真正海面與乾濕/降雨/外部逐材料及動量帳本，支援factor1/2/4與CFL內步，才第三步同原5000→0mm、1s、10%門檻驗收；原材料組成未知，映射明列不調參。再E017碳/E018動態分時AMR/LC07。原M1 15.7249046% FAIL（歷史baseline測試保留）、Ritter/外部泥沙FAIL、M34/LATEST/main/runtime/CSV/根清單不變，331E/13PLAY NOT_RUN、44前置。見[完整報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/3be46a3b54917ecb2d2513bb302a460d34caa133/docs/m1_authority_bridge_review.md)。

## 2026-12-14｜M1 第一步完成：公開增補整批原生恢復與歷史Node複驗（固定payload完成）
固定提交 [7b161c81c1de](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/7b161c81c1de511462108f9f889f3c9386dfb4e6)，分支 `dev/m1-overlay-batch-transport`。git DNS128及codeload仍不可用；獨立分支GitHub Actions公開唯讀封裝成功 run49229991559/artifact16724463221，實際下載981690bytes SHA256 bb215dfdba7fcca59de47ae7078a724218a544e776804f8808ed757ee0a977c0，內ZIP981540bytes SHA256 59c0b44c9231229f4cbda11ced2de2ea30ddc3a05f0c14c367851fdc8bba4909；原220固定公開路徑全數原生驗證/恢復、12先前檔吻合。保存至使用者檔案庫引擎/M1_public_overlay_cedc03cf_ARTIFACT.zip，再物化cmp完全一致，避免1日artifact過期；無私有ID/封存上傳。原44封存4450+214新增=4664合併新目錄，6重疊吻合，測後三目錄全SHA256/清單核對，變更/缺/額外0。固定至cedc03cf的payload完整，不是Git最新整個checkout，根metadata不覆寫、後續恢復工具另存。原生Node22.16.0歷史20+出水口12測試通過、兩次science完全等於舊42515bytes、兩次outlet一致且bins/SVG吻合；原M1 15.7249046%>10% FAIL，BLOCKED（非新候選驗收）。整批恢復Python8故障測試通過、工具/測試blob回讀與原生一致。3175708bytes公開payload→981690bytes含包裝，減69.09%，非實測耗時/求解加速。第一步固定payload恢復完成；下一步第二步權威候選整合，保留舊solver及原門檻，不重複搬運。E017碳/E018動態分時AMR、LC07獨立主機/責任容差仍待；M34/LATEST/main/runtime/根清單/CSV不變，331E/13PLAY NOT_RUN、44前置、Ritter/外部泥沙FAIL保留。見[完整報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/7b161c81c1de511462108f9f889f3c9386dfb4e6/docs/m1_overlay_batch_transport_review.md)。

## 2026-12-14｜M1 第一步續：公開疊加固定清單、無損備援與原生材料複驗（部分恢復）
固定提交 [e79e42ea0fae](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/e79e42ea0faed03d02ab1ff249ab47636eadf774)，分支 `dev/m1-public-overlay`。原生git DNS仍FAIL；44包4450原生payload再核對變更0額外0。固定原20及後續200新增=220路徑，另根SHA256SUMS改版只作元資料、0刪除。6已封存公開重疊native blob吻合；另6原生fresh subset（材料源及重播結果+4前輪恢復工作檔）69996bytes，合計12/220原生已驗、208缺（原20已遠端打包、188其餘待取），明列清單，不冒充完整最新恢復。原材料30814bytes經DEFLATE9407bytes備援搬入，git blob/SHA256吻合，原生Node22.16.0語法PASS、兩獨立程序+一staged重跑完全一致，包回6485bytes與舊V8 Git blob fb4b3b845c54b9f43d2c17b1ca445f433f58700e完全相同；非正式整合/現實驗證。新Python overlay工具8原生單元測試PASS，固定清單、拒絕損壞/越界/不完整/覆寫、fresh stage。6遠端capsules含26公共路徑，V8獨立fixed-Huffman解碼逐份blob/SHA256驗證，原20的SHA256吻合舊manifest；plain64 323112→125572 chars，減61.14%（不含JSON，未測耗時RSS），原20尚未原生搬入。原生loader及tests/6路徑pins GitHub回讀blob與原生相同。工具/清單/報告可重建，暫存跨會話不保證。下一步補208公開路徑，優先原20+舊20/12 Node複驗，再新權威候選整合，不反覆重跑材料；原M1 15.7249046% FAIL（本輪未重跑）、M34/LATEST/CSV/根清單/main/runtime不變，331E/13PLAY NOT_RUN、44前置，Ritter/外部泥沙FAIL保留。見[恢復報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/e79e42ea0faed03d02ab1ff249ab47636eadf774/docs/m1_public_overlay_review.md)。

## 2026-12-14｜M1 第零步：多路徑恢復及原生封存驗證（局部通過）
使用者確認新增第零步並保留原六步。固定提交 [cedc03cff994](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/cedc03cff994f7e3a15b0be8de2a059044b81295)，分支 `dev/m1-recovery-multipath`。實際git DNS失敗128，檔案庫原bytes備援成功，44包183558284bytes全數外層/內層/累積pin吻合，1178+3272=4450份實際恢復，原v0.11吻合；測後4450雜湊未變、額外0。舊M236清單欄位不相容初次失敗保留，新相容驗證不降雜湊門檻。原生Python工具/計畫/測試/結果均GitHub回讀blob與原生一致；9恢復+22歷史測試通過。快取44命中、增複製0bytes仍重驗，未測時間/RSS。預設離線，本地/檔案庫轉接實測；HTTPS有限重試注入測試，真下載未成功驗證、非HTTP Range或自動Git clone。原生准入CLI exit2 BLOCKED；歷史原M1e-alpha5 1/2/4兩進程重播一致，輸出65.736230969114/107.766397529105/127.874548313755kg、水固殘差0、2→4 15.7249046%>10% FAIL。未接新權威候選。下一步補原20公開-only及後續公開疊加，固定提交校驗後恢復完整最新研究目錄；暫存跨會話不保證，原檔案庫44包可重建；不公開私有封存。再依原六步接權威候選、原門檻重跑、補E017/E018、LC07/責任容差與正式審核。M34/LATEST/原CSV/根清單/main/runtime不變，331E/13PLAY NOT_RUN、44前置、Ritter/外部泥沙FAIL不變。見[恢復報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/cedc03cff994f7e3a15b0be8de2a059044b81295/docs/m1_recovery_multipath_review.md)。

## 2026-12-14｜M1 正式准入嘗試（BLOCKED／不放行）
使用者授權開始驗收；固定提交 [4440bc16966d](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/4440bc16966d3307d40e90ea071c7bb29a432823)，分支 `dev/m1-formal-gate-attempt-20261214`。原四CSV SHA256實算全符、331 E/13 PLAY NOT_RUN、88草案；44開放前置為M0 15（含LC07）/M1 11/M2 17/M3c 1，非44個M1。按原M1e-alpha5同場景同算式V8整數參考重跑1/2/4兩次一致，3組state/receipt與歷史吻合、2組trajectory與M261吻合，水固殘差0，輸出65.736230969114/107.766397529105/127.874548313755kg，差距縮小但2→4 15.7249046%>10% FAIL；非新未整合求解器的原生測試。最新材料registry再跑與原JSON一致；E016歷史原生五段讀回、非本輪重跑；E017碳、E018完整動態分時AMR及LC07獨立主機未完成。原生git DNS失敗、本輪未還原完整封存/未跑183來源完整稽核或原生准入CLI；11項局部證據仍非formal PASS，正式NOT_RUN不變。原始外部泥沙FAIL、Ritter FAIL保留，不為通過修改門檻。下一步原生封存恢復與相容權威候選整合，在原場景同門檻重跑，補E017/E018及責任容差與LC07，不反覆孤立研究。M34/LATEST/根清單/CSV/main/runtime不變。見[驗收報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/4440bc16966d3307d40e90ea071c7bb29a432823/docs/m1_formal_attempt_20261214_review.md)。

## 2026-12-14｜次網格第二十五階段：獨立材料物理與可替換閉合介面（工程局部通過）
固定提交 [c4329c0244c1](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c4329c0244c16b00d102dd6d57f3ea5b50bf6d96)，分支 `dev/m0r-268-material-registry`。實際前版2D共享面及順序分層，schema1獨立ID/粒徑/密度/FC形狀/侵蝕閾值/底載啟用、單一運行固定流體密度黏滯性、內建版本化FC/Stokes及WP/EB可選，非任意插件。原5類相容模式保留歷史浮力/底載密度不一致，24步17876請求全trace精確一致；物理模式3/7/7替換三組48步47424請求，逐材料守恆、解析沉降幾何、材料順序協調置換、14非法拒絕、checkpoint與不可變設定通過，最大水/動量/材料殘差6.66e-16/3.61e-16/1.11e-16。允許1–64材料但只動測3/5/7；替換Stokes含超適用範圍僅介面測試，無物理採用。常數31104→17次、全trace一致，未測耗時記憶體。兩次同隔離V8一致、程式/JSON/報告回讀核對。外部構成律FAIL及候選NOT_ADOPTED保留；原生複驗、完整封存、混合解析度材料整合、原始時序/獨立通量證據待補。下一步檢查原M1實際門檻依賴或其他獨立工程，不重複同資料調參；原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c4329c0244c16b00d102dd6d57f3ea5b50bf6d96/docs/m0r268_material_registry_review.md)。

## 2026-12-14｜次網格第二十四階段：文獻泥沙閉合候選與異源對照（不採用）
固定提交 [26dba12497d7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/26dba12497d78286f92999a518938c3127c6a52b)，分支 `dev/m0r-268-sediment-closure-candidates`。事前固定FC(18,1)/(20,1.1)/(24,1.2)不擬合，PDF公式及Koomans表2.3/2.6截圖核對，表2.8截圖失敗排除；原Naqshband MAPE21.43/12.80/3.21%，異源Koomans中位對照18.91/25.68/35.46%，各最大32.40/38.28/46.88%，均不符合雙源門檻。底載WP/Einstein-Brown/van Rijn原8組MAPE72.65/54.78/435.46%，因子2內3/2/0組，均FAIL。異源Liu2019五組觀察粒子運動，正值預測0/5、5/5、2/5，僅定性，非獨立通量定量通過。.8mm線性/對數質量分配至.5/1mm對WP/EB較最近分類更偏離連續公式，VR改善但非實測精度；不採用。直徑常數400→3次、輸出一致，兩次同隔離V8一致；程式/JSON/報告回讀核對，未測耗時記憶體。下一步取得獨立配對通量及粒徑/形狀/水溫/剪應力資料或轉向獨立工程，不再同資料調參。Lee原始時序及Dryad10.5061/dryad.34tmpg4nk（1.89GB登入下載）未取得，完整暫態未驗；原生複驗/完整封存待補。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/26dba12497d78286f92999a518938c3127c6a52b/docs/m0r268_closure_candidates_review.md)。

## 2026-12-14｜次網格第二十三階段：外部實驗泥沙構成律驗證（FAIL，非正式提升）
固定提交 [d7f9d5b13444](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/d7f9d5b1344404c4b837166bbf9be3af0919b113)，分支 `dev/m0r-268-external-sediment`。事前固定現有公式不擬合，出版社HTML數據Naqshband2017 Table2石英3唯一粒徑、Liu2024 Table1八組.8mm底載；連續粒徑公式非固定五類運行。沉降MAPE21.43%超20%門檻（最大27.61%），底載MAPE72.65%、3/8在0.5–2倍、兩組實測正但預測0，全部低估；最近1mm類固定實際剪應力7/8預測0。FAIL保留不調門檻；剪應力為計算、粒徑分布/形狀/水溫及臨界間歇性待釐清，不直接調閾值。五原沉降係數精確一致、八容量單位轉換通過；兩次同隔離V8一致、程式/JSON/報告回讀核對。重複粒徑公式5→3次、結果一致，未測耗時記憶體。Lee2022 Table1四組動床目標及UMN資料DOI10.13020/cqtn-mw22元資料核實，原始時序未取得（DOI端點不可用）、無完整暫態實驗比較。下一步取得可用原始時序與獨立訓練/驗證分組、改良低輸運與粒徑閉合，不用同數據擬合再驗收。原生Node/Python/歷史測試未重跑、DNS未重測、完整封存待補。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/d7f9d5b1344404c4b837166bbf9be3af0919b113/docs/m0r268_external_sediment_review.md)。

## 2026-12-14｜次網格第二十二階段：斜向獨立解析收斂與內部底載診斷（局部通過／候選不採用）
固定提交 [86f24a11a4ac](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/86f24a11a4ac9356c8c046e35db65b29b0ef9b24)，分支 `dev/m0r-268-oblique-reference`。事前固定週期平床非黏性SWE精確橫向剪切波＋被動示蹤，原flux2，k=(1,0)/(1,1)/(2,1)，16/32/64方格，9組597步3171840水力面。六振幅正規化L1序列單調下降、64格動量2.55/4.83/11.60%、示蹤.434/.670/1.940%，事前門檻通過；k波長不同非等波數各向同性，無動床/沉降/摩擦或外部實驗。最大全域水/動量/示蹤殘差1.25e-14/9.27e-15/1.44e-16。週期面拓撲29→1次構建、全state trace一致、未測耗時記憶體。另恢復粗所有者內部底載，保留1088水力面，gross相對細格差27.90→2.63%，床高/床粒徑分布誤差下降，但h/q誤差微增，事前規則NOT_ADOPTED，不調門檻。兩次同隔離V8一致，程式/JSON/報告回讀核對。下一步獨立實驗或公開數值暫態泥沙/床變對照、重構差異診斷，非重複調gross。原生Node/Python/歷史測試未重跑、DNS未重測、完整封存、混合乾濕/開邊界/分時/動態AMR欠項保留。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/86f24a11a4ac9356c8c046e35db65b29b0ef9b24/docs/m0r268_oblique_reference_review.md)。

## 2026-12-14｜次網格第二十一階段：二維混合所有者水力重構與動床（局部通過）
固定提交 [fad23f35306d](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/fad23f35306d4f7d0eb984b9f44948737edfc568)，分支 `dev/m0r-268-2d-mixed-owner`。6×6固定細柱、4個2×2粗所有者＋20細所有者，粗共水位/速度、保守水/懸浮重新分配、非均質順序分層/孔隙/床高保留。內部面僅解析側壓力、跳過內部水沙輸運及底載；實際Rusanov只在所有者邊界，局部細柱來源/摩擦/孔隙仍計算。6組112步75923泥沙請求（含零），7872實際Rusanov/1536解析內面，兩次同隔離V8一致、程式/JSON/報告回讀核對。靜水、90°旋轉（3.33e-16）、全細格與原2D全trace一致、3非法拒絕通過；全域水/動量/粒徑殘差6.66e-16/3.32e-16/1.11e-16。動態1344→1088實際水力面計算，減19.05%，保留解析壓力與重構成本，未測耗時記憶體。粗細共初態最大混合量綱差.0379491，底載.00493262 vs .00684114kg（低約27.9%），床高差及投影動能損失保留，非空間精度通過。下一步獨立任意角度/暫態收斂及內部底載診斷，不重複孤立守恆；混合乾濕/開邊界/分時/動態AMR、原生複驗/完整封存未完成。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/fad23f35306d4f7d0eb984b9f44948737edfc568/docs/m0r268_2d_mixed_review.md)。

## 2026-12-14｜次網格第二十階段：真二維共享面水沙動床（局部通過）
固定提交 [d3e0bd6f61e9](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/d3e0bd6f61e97c574781d93fde779ae14022d8b3)，分支 `dev/m0r-268-2d-moving-bed`。V8前版JS延伸6×6固定方格、非分裂雙動量、靜水重構Rusanov及切向通量、雙方向開步水沙共同庫存、向量剪應力投影底載、順序分層與有限孔隙回饋。9組137步11508面97796泥沙請求（含零），兩次同隔離V8輸出一致，程式/JSON/報告回讀核對。非平床靜水、90°及轉置（最大1.11e-16）、原一維擠出、單步解析、乾床13格濕化、CFL/重複收據拒絕通過。對角兩軸各480非零水面、均有底載/懸浮輸運；最大水/動量/粒徑殘差1.78e-15/5.97e-16/1.39e-16。快取剪應力2496→576、活性粒徑庫存2112→576，全trace一致，未測耗時記憶體。固定均質解析度，非真混合所有者/AMR、任意角度收斂或外部實驗；未測空間收斂，乾床無退水。下一步二維粗細共享面與非均質分層、任意角度及獨立解析/實驗。原生Node/Python/歷史測試未重跑、DNS未重測、完整封存待補。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/d3e0bd6f61e97c574781d93fde779ae14022d8b3/docs/m0r268_2d_moving_review.md)。

## 2026-12-14｜次網格第十九階段：非均質分層保留與動態水沙所有權重映射（局部通過，保留初版失敗）
固定提交 [6d5c72dd29fe](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6d5c72dd29fef914a77aa182f62fb762a5a30ebe)，分支 `dev/m0r-268-layered-subgrid-remap`。初版2df609f只驗端點連通標籤漏掉中間異區，保留失敗；修正逐子格核對、不調門檻。V8前版實際細格動床step不改，固定細柱保留水/動量、五粒徑、順序分層、孔隙與床高；1/2/4/8所有者僅管理視圖。24組×24期576重映射、9152所有者核對、18432子格核對、6拒絕，完整JSON還原。4動態歷程96步3168細面51552泥沙請求（含零），9576跨所有者/41976內部，與不改所有權的細格控制完整state/receipt一致；兩次同隔離V8輸出一致。最大全域水/動量/粒徑殘差1.78e-15/3.68e-16/4.44e-16，所有者水/粒徑2.59e-16/5.76e-17。索引候選訪問897780→109056，全trace一致，未測耗時記憶體，非整體加速。連通標籤僅禁止合併、非水力隔離；全細面仍計算，非實際粗格水力/2D/AMR。乾格僅靜態重映射，原生Node/Python/歷史測試未重跑、DNS未重測、完整封存與分層長期增長待補。下一步實際混合所有者多方向水力閉合、真2D共享面及獨立驗證，不再重複孤立重映射。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6d5c72dd29fef914a77aa182f62fb762a5a30ebe/docs/m0r268_layered_remap_review.md)。

## 2026-12-14｜次網格第十八階段：雙時間率動床與有界保守重映射（局部通過）
固定提交 [7e8a2cf58928](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/7e8a2cf58928a43a6bb503e68d78d423e09049c3)，分支 `dev/m0r-268-multirate-moving-bed`。V8前版JS延伸，粗水力面預測凍結、細格每微步更新；粗E/D與摩擦第二微步2dt，底載/分層/孔隙及影子幾何每微步仍更新，非完整獨立粗格排程。9組146微步17227泥沙請求（含零），兩次同隔離環境輸出一致，原始程式/JSON/報告回讀核對。共同初始庫存最大差6.66e-16；均質細分合併JSON完全還原，動態7→16格細分、非均質合併拒絕、靜水、單宏步解析、鏡像、晚到重複/過期/缺漏收據及CFL拒絕通過。最大水/動量/粒徑質量殘差8.88e-16/3.76e-16/1.67e-16。快取face128→88、全trace相同；粗E400→200是不同積分排程，未測耗時記憶體。不宣稱整體加速。共同支撐細格底載仍明顯不同，誤差僅敏感性；非均質子格保留/動態合併、真2D、獨立實驗、完整原生封存及分層長期增長待補。原生Node/Python及歷史測試未重跑、DNS未重測。下一步非均質子格重映射或真2D多方向整合，不重複均質測試；原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/7e8a2cf58928a43a6bb503e68d78d423e09049c3/docs/m0r268_multirate_moving_review.md)。

## 2026-12-14｜次網格第十七階段：固定粗細混合網格動床共同收據（局部通過）
固定提交 [e6703025e6cb](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/e6703025e6cbd7e8210dad10f17ff5513a86ead1)，分支 `dev/m0r-268-mixed-moving-bed`。V8移植原水力面與分層、孔隙公式，1/2/4寬度共同dt，6組97步13267泥沙請求（含零），兩次同隔離環境函數輸出一致，原始程式與JSON及報告回讀核對。非平床靜水、單步解析、反向鏡像、CFL/重複收據拒絕及原狀態保護通過；動態80跨粗細水面事件。最大水/動量/逐粒徑殘差8.88e-16/3.97e-16/1.67e-16。索引/掃描全trace一致，候選訪問17920→1792，未測時間/記憶體，不宣稱整體加速。固定封閉一維、粗格平床，粗細中心初始取樣非嚴格共同支撐，時間/空間比較僅敏感性；非原生Python或真多速/2D/AMR。DNS重測失敗，原生Node/歷史測試未重跑，完整封存待補。下一步共同初始庫存、真正粗細分時同步水沙/分層、動態重映射、2D方向與獨立驗證；保留長期分層封包增長。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/e6703025e6cbd7e8210dad10f17ff5513a86ead1/docs/m0r268_mixed_moving_review.md)。

## 2026-12-14｜次網格第十六階段：動床乾濕、有限孔隙水與開放邊界（局部通過）
固定提交 [a7b6da283773](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/a7b6da28377314f9e5e763ccbda7e9ee1a8e6126)，分支 `dev/m0r-268-wetdry-open`。八研究檔及獨立清單回讀核對；原生核對依賴、7歷史靜水測試PASS。原face與有序分層，左牆右指定水位ghost（非特徵輻射或實海），逐粒徑懸浮進出口、內部底載、開步共同庫存；有限孔隙保留/釋放/吸收，允許未飽和，完全乾燥局部沉積剩餘懸浮。7原生案例318步88590泥沙請求、兩次輸出一致，兩個乾床前緣各5格濕化，原7組無濕轉乾，追加事前固定兩步控制：16薄水膜格實際吸水乾燥、16沉積、下步入水1格復濕、真正CFL拒絕原狀態不變，兩次追加輸出一致。原7組最大水/動量/粒徑質量殘差4.44e-16/1.11e-16/3.99e-17；開放輸出水.0737201m3、輸入.1641767m3、反向邊界皆有水沙交換；強制6拒絕含duration/CFL、無自然重試，非實海岸退水驗證。16格索引耗時比.987012、4/5快、tracemalloc峰198502→199784，微小收益不採預設。孔隙瞬時局部閉合非Darcy、無外部底載、真2D/AMR/自然退水及前緣精度待補；下一步混合解析度同步的實際水沙/分層幾何共同收據及獨立解析/實驗，再重跑原M1，保留長期沉積封包增長及完整封存欠項。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置不變，DNS本輪未重測，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a7b6da28377314f9e5e763ccbda7e9ee1a8e6126/docs/m0r268_wetdry_open_review.md)。

## 2026-12-14｜次網格第十五階段：Exner 分層床高與飽和孔隙水水力反饋（局部通過）
固定提交 [ec37c9a5f671](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ec37c9a5f67162df1e3216e70408fd2ec838c039)，分支 `dev/m0r-268-exner-pore-feedback`。五研究檔及獨立清單回讀核對。原生五依賴SHA256相符、7歷史靜水測試PASS；實際joint_hydro實付收據接入分層庫存、固體/孔隙/總體積及床高、飽和孔隙容量變化與地表水/動量帳本；下步原face使用新床。7組（6動床1固定床對照）529步20913面342825泥沙請求、1212共同競爭，兩次科學輸出一致，批次第二次重播曾逾時拆開成功。32格動床最大升降+.028626/-.087319mm、64格+.047470/-.119114mm，水/動量/逐粒徑最大殘差1.78e-15/7.77e-16/2.78e-17，單步解析混合單位最大差4.93e-21；固定床比較及時間步敏感性非獨立收斂。幾何微基準預加權耗時比.851539、5/5快、tracemalloc峰149040→80760，最大幾何/耦合h/q/z差2.71e-20、另驗S零差，未逐層trace比較。160步封包最多323（初始3），長期分層儲存增長需處理。飽和瞬時局部孔隙模型、固定乾質量活性目標、全濕封閉一維、非現實校準。下一步動態乾濕/開邊界、孔隙不足與安全重試、出口水沙帳本，後續混合解析度、獨立驗證及原M1；分層壓縮平行保留。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置不變；完整原生封存/舊Node及先前大型數據補傳待辦，DNS本輪未重測，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/ec37c9a5f67162df1e3216e70408fd2ec838c039/docs/m0r268_exner_pore_review.md)。

## 2026-12-14｜次網格第十四階段：分層庫存、固體密度與孔隙幾何（局部通過）
固定提交 [5d7c659b59dc](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/5d7c659b59dc5b5ea9dfec5609a9f41e36040e15)，分支 `dev/m0r-268-stratified-volume`。五研究檔及獨立清單回讀核對。稽核grain_volume/mixed_grain_volume/morphology_rate，既有檔不改。五示例密度、三孔隙率、整數mg與精確BigInt有理體積；表層優先扣開步活性庫存、新沉積後置、有限底層依順序補給、活性底端埋藏，分割保留孔隙率及順序。24歷程×20期共17920柱交易，兩次隔離V8科學輸出一致、直接有理/預加權全歷程一致、各粒徑質量與固體/孔隙/總體積/厚度變化精確、重新分類無幾何變化、5非法拒絕。128柱×32封包幾何微基準中位耗時比.033493、5/5快，記憶體未測，非整體求解器加速。最大42封包/柱（初始5），長期分層儲存增長待處理；活性目標仍乾質量、孔隙是空間容量不是實際水量、物理參數未校準、指定交換非實際水力收據。下一步將前輪實付逐粒徑交換接入分層庫存，按Exner質量體積轉換床高，再建立孔隙水帳本與實際水力重構；保留固定床對照、獨立解析/實驗及原M1門檻。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置不變。原生完整封存及先前大型原始數據補傳待辦，DNS本輪未重測，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d7c659b59dc5b5ea9dfec5609a9f41e36040e15/docs/m0r268_stratified_volume_review.md)。

## 2026-12-14｜次網格第十三階段：實際水力與懸浮/底載共同活性層（局部通過）
固定提交 [b218fea77eee](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/b218fea77eeedf6c6da1a74a1afe0b261bf9b42e)，分支 `dev/m0r-268-joint-hydro`。五研究檔及獨立清單回讀核對。原生Python核對四依賴SHA256、原7靜水測試PASS；重用原face與Manning研究剪應力、分開gross單向侵蝕/沉積請求、逐粒徑懸浮與底載共享開步活性庫存、平流與沉積共享開步懸浮、有限底層交換後補給/埋藏。MPM僅.5/1mm，三細粒底載停用、懸浮保留；非校準皮膚剪應力或總載分配。5原生案例448步18240水力面299328泥沙收據、薄活性層1212共同競爭/1213活性限流，懸浮限流未觸發。兩次科學輸出一致，解析靜水沉降誤差6.51e-19kg，最大水/動量/粒徑質量殘差4.44e-16/1.11e-15/5.55e-17，時間步敏感性非收斂驗證。64格剪應力預計算耗時比.990446、4/5快、tracemalloc峰331084→331084，收益微小保留可選。原生摘要4798 bytes完整回讀，記錄逐步trace雜湊而非所有收據陣列。下一步分層庫存、密度與孔隙率體積，再Exner床高、孔隙水帳本及水力回饋；開邊界/乾濕/AMR及獨立實驗待完成。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34/44前置不變。上一輪grain hydro原始165190 bytes SHA256重驗相符仍待補傳，完整封存/舊Node未重驗，DNS本輪未重測，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b218fea77eeedf6c6da1a74a1afe0b261bf9b42e/docs/m0r268_joint_hydro_review.md)。

## 2026-12-14｜次網格第十二階段：懸浮侵蝕與底載共同活性庫存（局部通過）
固定提交 [c2138fa30853](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c2138fa30853453bbda7ac7badad7705e18eb049)，分支 `dev/m0r-268-joint-sediment-budget`。五研究檔及獨立清單回讀核對。對照M1e alpha1/3/9及HEC-RAS活性層/總載/Exner、Delft3D、GAIA；整理六個工程階段（非六正式門檻）：共同庫存、密度孔隙率與分層、Exner、地形水力/乾濕/開邊界、多解析度及獨立實驗、原M1回歸。精確整數共同開步庫存，懸浮侵蝕與底載共同限額，沉積使用開步懸浮；禁止新入流/侵蝕/沉積信用。1872小分配核對、24歷程×20步、493431請求收據、309956受限、126335供體粒徑競爭超額組，兩次V8輸出一致、掃描/索引全歷程一致、逐粒徑累計質量精確、5非法拒絕。10庫存兩需求8/8實付5/5，無新信用。128格索引中位耗時比.030848、5/5快，僅對刻意逐組掃描基線，非整體物理效能，記憶體未測。指定請求及數值分配規則，尚非物理總載分配；下一步實際水力剪應力、明確gross侵蝕/沉積、底載共同付款、同步補給，再做孔隙率與Exner。不把舊net交換當gross通量，不重複計算總載。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34與44前置不變；原生全封存/舊Node及先前grain hydro完整數據補傳待辦，DNS本輪未重測，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c2138fa30853453bbda7ac7badad7705e18eb049/docs/m0r268_joint_budget_review.md)。

## 2026-12-14｜次網格第十一階段：逐粒徑底載與有限活性層（局部通過，保留初版失敗）
固定提交 [80f08e655d51](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/80f08e655d510dbaf8758bf94302caa38ca51801)，分支 `dev/m0r-268-bedload-active-layer`。六研究檔及獨立清單回讀核對，完整605266 bytes科學JSON已上傳。依HEC-RAS 1D Wong–Parker修正MPM容量，指定有號有效剪應力、開步活性層逐粒徑有限庫存、同步點有限底層補給與埋藏。細粒.063/.125/.25mm低於MPM實驗適用範圍，僅診斷。初版隨機歷程第15步負活性庫存-4.34e-19kg，保留失敗及事前修正紀錄；逐筆扣開步剩餘、分開入流，未截斷負值或調門檻。修正版24歷程×20步、35840面收據、44959供體粒徑限流，兩次V8輸出一致、掃描/索引全歷程一致、最大累計逐粒徑相對殘差2.17e-15；單粒徑解析耗盡、週期平衡、門檻、反向、分選、補給埋藏、雙出口及無入流信用、5非法拒絕通過。128格索引耗時比.790179、5/5快、記憶體未測。尚非實際水流底載、無懸浮競爭、孔隙率/床高/分層回饋。下一步共同開步活性層預算，底載與懸浮侵蝕禁止雙花，接實際剪應力後做孔隙率Exner體積床高及水力回饋。上一輪165190 bytes原始數據本地SHA256相符，Git blob查詢404仍待上傳；原生全封存/舊Node待補，DNS本輪未重測。M34、原M1 15.7249% FAIL、Ritter .180569m FAIL、44前置及LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/80f08e655d510dbaf8758bf94302caa38ca51801/docs/m0r268_bedload_active_review.md)。

## 2026-12-14｜次網格第十階段：實際水力剪應力與逐粒徑懸浮輸運（局部通過）
固定提交 [415254535ec9](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/415254535ec96fc74c8b20ddc88ce9cd4d7439fb)，分支 `dev/m0r-268-grain-hydro`。五研究檔及獨立清單回讀核對，原生Python3.13.5重驗三歷史檔SHA256及7靜水測試PASS；兩次科學輸出位元組一致。原face、Manning寬淺河道摩擦與剪應力（n=.025研究值）、前後半交換及共享水量逐粒徑輸運，牆/床/摩擦衝量分帳。9案例1362步164844面計算159755非零水交換；5粒徑32/64/128/256解析平流沉降相對L1 .950587%/.471719%/.237011%/.118742%單調下降；摩擦解析、非平床靜水沉降、有限庫存、兩粒徑排水/出口手算、4非法拒絕通過。全濕動態有各粒徑淨侵蝕/沉積及摩擦，最大水/動量/粒徑質量殘差4.44e-16/1.33e-15/4.16e-17；時間步敏感性非收斂證明。128格快取耗時比.986782、5/5快、tracemalloc峰288808→290664，微小收益不採預設。固定1D床、合成侵蝕參數、非真實校準，尚無底載、床高回饋、動態乾濕及AMR。**完整原始165190 bytes陣列本輪未上傳**，已上傳原生摘要、逐案例狀態SHA256、完整原始SHA256 aa4f3a8b951677f663e16e3db9d7e8e85a559a64a55a376646c78feb1f900486、效能與可重現程式，完整原始傳輸待補。下一步逐粒徑底床輸運與有限活性層、孔隙率Exner床高/體積帳本及水力回饋；保留動態AMR、外部驗證及原M1 15.7249% FAIL、Ritter .180569m FAIL、M34與44前置。Git DNS重測失敗，完整封存/舊Node待補，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/415254535ec96fc74c8b20ddc88ce9cd4d7439fb/docs/m0r268_grain_hydro_review.md)。

## 2026-12-14｜次網格第九階段：粒徑依賴沉降與有限床侵蝕交換（局部通過）
固定提交 [dd50831a4187](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/dd50831a4187ca0165c70ef251eba3ace1d1bd20)，分支 `dev/m0r-268-grain-exchange`。五研究檔與獨立清單已回讀核對。稽核既有rate_sediment/variable_sediment_reference/grain_volume/morphology_rate，不改舊檔。Ferguson–Church沉降速度、示例固定Shields .045、合成侵蝕係數.1/s，非已校準物理。5粒徑.063/.125/.25/.5/1mm、40固定案例×5時間細分、19840步/方法、25非零Euler曲線單調下降、15零曲線；5變動歷程20階段640精確交換步及5無出口乾燥事件；最大解析差1.22e-15kg、質量殘差1.78e-15kg，5非法拒絕。兩次隔離V8完整科學輸出一致。256格×5粒徑×64步同條件係數快取81920→5呼叫、中位耗時比.589005、5/5快、記憶體未測，非整體求解器效能。交換轉移量不是累積總侵蝕/沉積通量；不含真水流、黏聚、粒徑相互作用、底載及床回饋；乾事件限定無出口。下一步水力狀態推導剪應力、逐粒徑共享水量通量、獨立平流沉降解析與分裂誤差，後續底載、活性層及Exner回饋。動態AMR與外部驗證欠項保留，M34、原M1 15.7249% FAIL、Ritter .180569m FAIL、44前置不變。原生全封存/舊Node待補、DNS本輪未重測、LATEST及根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dd50831a4187ca0165c70ef251eba3ace1d1bd20/docs/m0r268_grain_exchange_review.md)。

## 2026-12-14｜次網格第八階段：粗細時間同步與共享收據（局部通過）
固定提交 [0fba5fd9a1c3](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/0fba5fd9a1c357f6b3e8ecc467f6d5cbdd9281af)，分支 `dev/m0r-268-adaptive-time-sync`。五研究檔與獨立清單已回讀核對，原生Python3.13.5核實4歷史/依賴檔SHA256、7靜水測試通過，兩次新科學輸出逐位元組一致。固定混合寬度4/1所有者，2微步粗格凍結水力預測、每微步影子庫存/示蹤物入帳，原face及雙側壓力、牆床衝量、收據身份重播。6案例×2時間步及同步點平衡重映射，380宏步760微步11580面收據（含牆及零流），2切換；3靜水水/示蹤零差。動態水/示蹤相對同步解差隨dt減半下降，最細最大水.0028802%/示蹤.0045959%；異步帳本最大8.88e-16/4.44e-16/0。第二微步注入重複/遺漏/過期收據及超大CFL共4拒絕，原狀態不變、安全手動重試成功；非持久exactly-once或自然觸發重試。32細片face600→480；128細片相同凍結預測快取1560→960，中位耗時比.983469、4/5快、tracemalloc峰101480→104616，收益微小、不採預設。影子重建與再分箱仍每微步，非完整獨立排程AMR。下一步獨立解析沉降/侵蝕交換及粒徑/床庫存驗收後接水力；未解動態分塊反覆、多門檻分支、自然重試、正式時空收斂與全封存列為門檻，不重複孤立凍結預測。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34、44前置不變；Git DNS再測失敗，完整歷史/舊Node待補、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/0fba5fd9a1c357f6b3e8ecc467f6d5cbdd9281af/docs/m0r268_adaptive_time_sync_review.md)。

## 2026-12-14｜次網格第七階段：實際水力通量與動態自適應所有者（局部通過）
固定提交 [ef927ce919c7](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ef927ce919c764426bd56c44256152af5e59d3c9)，分支 `dev/m0r-268-adaptive-hydro-bridge`。八研究檔及獨立清單回讀核對。原生Python3.13.5重驗3歷史檔SHA256及7靜水測試PASS，兩次原始及兩次補充科學輸出各自位元組一致。1D寬度1/2/4所有者共水位速度，直接重用原face只算活躍邊界、內部壓力差入床衝量，非偷偷全細格水力；細片庫存仍保留。7組自適應127步、固定細格149步及固定粗格7步；三靜水水量/示蹤分布零差。32細格潰壩45合併/38細分、最少14所有者、face990→590、水深與示蹤L1 .494374%；發現乾側初始濃度無實際庫存，保留原結果並事前固定2全濕補驗：交錯/脈衝示蹤L1 1.339412%/.419952%，水深.469378%，face924→479、最少13所有者。最大水/動量/示蹤帳本0/6.66e-16/4.44e-16，合併能量損失記錄，非物理收斂。128細片快取耗時比.903815、5/5較快、tracemalloc峰92616→145824，僅可選，非無條件採用。實際動態無重試觸發，分支多門檻容量尚未接入，乾脊附近合併/細分反覆；未完成粗細分時、任意2D及真泥沙。下一步E018同步收據與同步點重映射、壓力帳本、反覆切換與極端拒絕補驗。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34與44前置不變。Git DNS再測失敗、全封存/舊Node待補、LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/ef927ce919c764426bd56c44256152af5e59d3c9/docs/m0r268_adaptive_hydro_review.md)。

## 2026-12-14｜次網格第六階段：非均勻庫存動態所有權重映射（局部通過）
固定提交 [6ee143fd4ceb](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6ee143fd4cebb465684da6b8aea836477a069450)，分支 `dev/m0r-268-nonuniform-adaptive-remap`。五研究檔及獨立清單已回讀；兩次隔離V8科學輸出一致。稽核T05/E017/E018，新增固定細片、隔離分量、混合1/2/4/8寬度所有者；保留細片水、動量、非均勻示蹤、固體，粗格不另存可支用庫存。24組各24期、576分塊變更、3575舊所有者被細分/4061新所有者合併（非原子操作數）、29680指定通量、86016細片階段對照，11783非整數理想示蹤請求；逐期兩實作完全一致、各分量整數帳本精確、均勻濃度精確、10拒絕控制。保留0/8非均勻示蹤而非合併後均化4/4，禁止跨隔離分量合併及本步新入水支出。128細片配對索引耗時比.715953、5/5較快，記憶體未測。仍保留完整細片庫存、指定細片水量、腳本決定分塊；非物理自適應或正式E017/E018整合，不宣稱壓縮記憶體或水力加速。下一步將原有獨立分量實際靜水重構面收據接入混合所有者，含牆床衝量、非均勻庫存與粗細時間同步、拒絕重複通量；不能以全細格水力作正式粗格求解。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34與44前置不變；原生全封存/舊Node待補，DNS本輪未重測，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6ee143fd4cebb465684da6b8aea836477a069450/docs/m0r268_adaptive_nonuniform_review.md)。

## 2026-12-14｜次網格第五階段：獨立分量動量及多高度通量整合（局部通過）
固定提交 [496b4b63bba2](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/496b4b63bba281b63d8d7ac8a49ecf15facf0739)，分支 `dev/m0r-268-compartment-momentum`。五研究檔與獨立清單已回讀，原生Python3.13.5兩次新科學輸出一致、3歷史檔SHA256核對及原7靜水測試通過。10組672接受步/實作，4靜止案例498步零水量漂移、最大動量8.41e-17；分支多出口獨立庫存、牆床衝量、均勻/非均勻示蹤及鏡像通過；原單條帶求解器差1.11e-16。水/動量/示蹤物帳本最大2.22e-16/1.55e-15/1.11e-16，均勻C精確。拒絕超大dt與3合成巢狀容量控制通過，真實動態案例未觸發重試，仍需壓力情況補驗；不可縮放壓力。CFL細化僅敏感性、非收斂證明。3欄×128重複細片呼叫9216→280，耗時比.577547、5/5較快、tracemalloc峰146328→134392 bytes；局部候選。固定縱向幾何、各分量內共同水位速度，不是任意2D或動態拓樸。下一步非均勻庫存真實split/merge及E017/E018通量同步，保持互不連通所有權、保留未觸發拒絕及外部收斂驗收。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34、44正式前置不變；Git DNS仍失敗，完整封存及舊Node待補，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/496b4b63bba281b63d8d7ac8a49ecf15facf0739/docs/m0r268_compartment_momentum_review.md)。

## 2026-12-14｜次網格第四階段：多高度出口分層限流（局部通過）
固定提交 [2ed28fc86937](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/2ed28fc8693753a7fde629adc5831114dbddc0fe)，分支 `dev/m0r-268-multicrest-drain`。五個研究檔與獨立清單已回讀。原生Python 3.13.5重驗3歷史檔SHA256、7靜水測試通過；新精確Fraction分層限流兩次輸出一致。240隨機案例、4155出口請求/4034限流、6648巢狀容量及公平性核對、6手算與5拒絕控制；逐層參考與PAVA完全相等且排列不變。高低出口手算舊1/1→新2/6，守恆；4水體同時交換以開步庫存為限，無乾格示蹤殘留。直接調用原face取得水量請求，小dt不限制、故意超大dt限流；僅水/被動示蹤物入帳，未更新動量，非SWE穩定性證明。128出口PAVA配對耗時比.064575、5/5較快，tracemalloc峰55640→69552 bytes，記憶體增加，僅局部可選候選。暫停孤立限流研究；下一步分量獨立水位與截面實際共享水、示蹤及雙側動量通量、牆床衝量整合，拒絕不安全時間步，不能直接縮放壓力。再接E017/E018真實非均勻庫存重映射與同步。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34與正式44前置不變。Git DNS仍失敗，完整封存/舊Node待補，LATEST及根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2ed28fc8693753a7fde629adc5831114dbddc0fe/docs/m0r268_multicrest_review.md)。

## 2026-12-14｜次網格第三階段：原始靜水重構＋截面動量接口（局部通過）
固定提交 [22d1d24d941a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/22d1d24d941a92980cdc86736574413b3c114313)，分支 `dev/m0r-268-subgrid-pressure`。六個研究檔與獨立清單已回讀。由連接器文本原生恢復三個歷史檔並逐SHA256/Git blob核對，原始靜水重構7測試全通過；原生Python 3.13.5執行新接口兩次科學輸出位元組一致。直接調用原始face，8組、每實作528步；全濕/部分濕/全乾/山脊隔離4靜止案例零漂移零流量，原始複製截面動態對照最大差5.55e-17、鏡像零差；解析截面壓力符合、通水截面.625。水與示蹤物殘差在此浮點案例為零，含牆/床衝量動量最大4.44e-16，均勻濃度零差。32格×64重複細片快取40128→1881原始face呼叫，中位耗時比.340726、5/5較快、tracemalloc峰117520→115664 bytes，僅局部。此為單一連通截面共水位/速度假設，不是任意多分量、動態AMR或外部收斂；多高度出口限流尚待補。下一步獨立多門檻供體限制與分量水位實際通量，保留非均勻泥沙庫存後接E017/E018動態細化與同步。原始M1 15.7249% FAIL、Ritter .180569m FAIL、M34及正式44前置不變。原生Git DNS再測失敗，僅3歷史檔局部恢復，完整封存及既往Node待補，LATEST/根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/22d1d24d941a92980cdc86736574413b3c114313/docs/m0r268_subgrid_pressure_review.md)。

## 2026-12-14｜次網格第二階段：獨立水位與填溢（簡化水頭模型）
固定提交 [ff738eb8bc6c](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ff738eb8bc6c8d08ab2e71a7364d3e83fd18bc0c)，分支 `dev/m0r-268-subgrid-fill-spill`。五個研究檔與獨立清單已回讀，兩次隔離V8科學輸出一致。既有swe_2d/topography靜水重構已稽核、未重跑或改寫。三組解析儲水網路各64/128/256/512步，最細水位誤差 .000528998/.000528998/.000706591，全部單調下降並通過.005門檻；另兩組非平床四水體、等水位靜止、不同水位山脊隔離及反向流，4非法拒絕。最大浮點水/示蹤物殘差1.42e-14/2.49e-14，均勻C=.25精確，無儲水重力位能增加。16水體×64細片128步快取對照中位耗時比.038822、5/5快，為直接體積掃描對照，非整體引擎，記憶體未測。此為線性水頭交換而非完整SWE或實際堰流校準，未整合動量及地形源項；多高程出口共同供體限制未觸發、可能過度限制低出口，須獨立測試。下一步原有靜水重構實跑及壓力平衡，接次網格截面與動量，補多出口排水，再接E017/E018真實動態AMR及泥沙。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34與44前置不變，原生Git DNS再測失敗、完整封存/Node待補，LATEST與根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/ff738eb8bc6c8d08ab2e71a7364d3e83fd18bc0c/docs/m0r268_subgrid_fill_spill_review.md)。

## 2026-12-14｜使用者同意：次網格物理＋AMR＋守恆輸運（第一階段連通幾何）
固定提交 [910f8f2f4804](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/910f8f2f480453f13b9c5250f1c8beddf21c6826)，分支 `dev/m0r-268-connected-subgrid`。五個研究檔與獨立清單已回讀；[長期開發順序與外部工程參考](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/910f8f2f480453f13b9c5250f1c8beddf21c6826/docs/m0r268_connected_subgrid_protocol.md) 已固定。稽核既有G1、shore、mixed hydrostatic、E017/E018，保留成果不重寫。12組合成地形、228水位查詢、12634連通分量及固定拓樸反算、912分塊對照、147782局部庫存所有者與191991跨所有者面實例；BFS與union-find結果完全一致，水/標記示蹤庫存精確，6拒絕控制，兩次隔離V8科學輸出一致。同高程分布與蓄水量仍可能有不同連通性；門檻高程相等不通水。32格邊長152次查詢、15快取項，配對耗時比.240741、5/5較快，記憶體未測。此為靜態連通幾何與分塊守恆對照，非動態AMR、非獨立水頭求解或實際泥沙輸運。下一步用既有非平床靜水重構與分量獨立水位、填溢/通量帳本，接真實AMR同步與水沙輸運，再逐項侵蝕沉積、底床輸運及Exner回饋；外部解析與水槽對照後回原M1，禁止依賴全細格求解作正式粗格。原M1 15.7249% FAIL、Ritter .180569m FAIL、M34、44前置及正式限制均不變；完整封存/原生Node待補，DNS本輪未重測，LATEST及根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/910f8f2f480453f13b9c5250f1c8beddf21c6826/docs/m0r268_connected_subgrid_review.md)。

## 2026-12-14｜M268 MUSCL＋SSPRK2 高階重構（研究旁支；前緣仍失敗）
固定提交 [6021d6cba175](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6021d6cba17551a465dc2e12067a75f7a6c1b58b)，分支 `dev/m0r-268-ritter-muscl-ssp`。五個研究檔與獨立清單已回讀，兩次隔離V8科學輸出一致。100/200/400/800格水深、流量及前緣誤差均逐次下降；800格水深L1 .170547%、流量 .907381%、流速MAE .00460657m/s，前緣.180569m仍超.15m，整體FAIL。400格CFL .25/.125/.0625前緣均.249319m；縮時步未改善前緣。拒絕無效階段並減半時間步，不裁切庫存；浮點帳本容許內，均勻示蹤物精確，5控制通過。共享面400格1204000→603505次，配對中位耗時比.614047、5/5快，記憶體未測；未跨求解器測速。三輪前緣研究均保留FAIL，暫停平床前緣重複研究，轉非平床靜水平衡／hydrostatic reconstruction，包含乾濕格、壓力與地形源項平衡；日後再回前緣做獨立方法或事前固定更細網格測試，不改門檻。先前完整封存/原生Node待補，本輪未重測DNS。M34基線、原M1 15.7249% FAIL、44前置及全部正式限制保留，LATEST與根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6021d6cba17551a465dc2e12067a75f7a6c1b58b/docs/m0r268_muscl_ssp_review.md)。

## 2026-12-14｜M268 精確 Riemann 對照（研究旁支；前緣仍失敗）
固定提交 [b3a6f93f14e2](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/b3a6f93f14e22652d5ef70a003f9883c69fc1f0a)，分支 `dev/m0r-268-ritter-exact-riemann`。六個研究檔與獨立清單已回讀。原始極淺水求根區間失敗保留，推導上界後全四解析度完成；原HLL歷史結果精確重現，兩次精確候選隔離V8輸出一致。800格水深L1 .661078%、流量3.139457%、流速MAE .0238953m/s均通過；前緣.293069→.243069m仍超.15m，整體FAIL；解析格平均採樣誤差僅.005569m，非主要差距。10解析/通量檢查、3非法拒絕，浮點守恆殘差容許內，均勻示蹤物精確。共享面400格188800→94636次，配對中位耗時比.508578、5/5快；共享精確求解對HLL耗時比5.437126，記憶體未測。精確Riemann只保留為參考不替換正式核心。下一步停止一階波速調參，事前固定正性保持高階重構/SSP時間步或前緣方法，同門檻測試並獨立檢查時間細化；若缺新證據則轉獨立地形靜水平衡，不阻塞其他模組。先前完整封存/原生Node仍待補，DNS此前阻礙未解、本輪未重測。M34基線、原M1 15.7249% FAIL、44前置及所有正式限制保留，LATEST與根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b3a6f93f14e22652d5ef70a003f9883c69fc1f0a/docs/m0r268_exact_riemann_review.md)。

## 2026-12-14｜M268 獨立 Ritter 乾床水動力基準（研究旁支；前緣失敗）
固定提交 [ac8f32662520](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ac8f326625200b17ad0555fd33e70305c7b6f6d2)，分支 `dev/m0r-268-ritter-hydrodynamics`。六個研究檔與獨立清單已回讀；事前協議先固定。原始浮點次正規數導致乾格殘餘動量失敗已保留，修正版只在雙側水深<1e-280m之面停用不可解析通量，無庫存裁切。100/200/400/800格 HLL 自主求解，兩次隔離V8結果完全一致，水深/流量L1單調下降；800格水深0.599625%、流量3.212972%、流速MAE0.0220233m/s，均通過，惟前緣誤差0.293069m超過0.15m，整體FAIL。水/動量/示蹤物浮點帳本最大殘差8.88e-15/3.33e-15/2.22e-15，均勻C=.25精確，6解析/通量檢查、3非法輸入拒絕。共享面通量400格計算182400→91428次，配對中位耗時比0.540881，5/5快，記憶體未測；僅研究工具。原生Git DNS仍失敗，完整封存及原生Node未補。下一步保留前緣FAIL，先定量參考採樣差異，再以相同門檻比較獨立精確Riemann或有文獻支持的正性保持求解器；勿降低門檻或提前耦合泥沙。M34基線、原M1 15.7249% FAIL、44前置及全部正式限制保留，LATEST與根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/ac8f326625200b17ad0555fd33e70305c7b6f6d2/docs/m0r268_ritter_review.md)。

## 2026-12-14｜M268 動態乾濕潮汐解析參考（研究旁支）
固定提交 [ec9f7a6963c1](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ec9f7a6963c1bbd9f768b9e92f39a2a910fd79e2)，分支 `dev/m0r-268-dynamic-tide-reference`。五個研究檔與獨立清單已回讀；原生 Python 3.13.5 兩次輸出位元組相同。16組指定變水深/潮汐時序，每實作11916事件，480濕化、480乾涸，離散水沙與外部邊界守恆全部精確。均勻C=1/4精確，非均勻與獨立有理數混合參考逐事件比較全部在事前捨入界限內，最大L1 96.6382892386985整數單位（262144單位脈衝）。多出口完全乾涸最大餘數分配及人工海陸所有權重置通過，5拒絕控制。局部核對646720→24264，64格配對中位耗時比0.525776，5/5快，tracemalloc峰值533672→533608 bytes；僅本夾具候選，非正式核心。指定水流非水力求解，無真實移動海岸或侵蝕沉積證明。原生Git DNS再測失敗，先前完整封存/公開覆蓋/Node仍待補。下一步轉入真正獨立水動力解析基準（例如Ritter乾床潰壩），先凍結假設與驗收門檻再實作，使用實際求解水通量驗水沙一致性。M34、M1 15.7249% FAIL、44前置與全部正式限制保留，LATEST與根清單不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/ec9f7a6963c1bbd9f768b9e92f39a2a910fd79e2/docs/m0r268_dynamic_tide_review.md)。

## 2026-12-14｜M268 共同水流時間合併（研究旁支）
固定提交 [63f6a43c6cec](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/63f6a43c6cec56b85088d2d460dd442d9623de7d)，分支 `dev/m0r-268-time-window-88-pulses`。五個研究檔與獨立清單已回讀，LATEST與原有根清單不改。先固定事前研究門檻，再對88獨立示蹤脈衝執行1/2/4/8/16步合併。原始64步全部來源存量及出口精確重現，兩次科學結果完全一致。2倍合併32步，L1總量0.169114335734kg、單來源最大0.030825380694kg、出口絕對差總和0.016535563158kg，三項研究門檻通過；4倍單來源最大0.374497104634kg而失敗；8/16倍供體超額拒絕。完成案例每實作996800格步，3反例拒絕、1事件時序反例通過。2倍索引耗時比0.348485、5/5較快、記憶體未測，不代表正式引擎加速。保留精確時序基準，2倍僅局部候選，4/8/16不採用，不再反覆研究固定遮罩時間合併。原生DNS再測失敗，隔離V8驗證，完整封存/原生Node仍待補。下一步先補原公開覆蓋恢復，再做獨立變水深、動態乾濕與海域重置、明確邊界帳本、獨立水力收斂及完整侵蝕沉積耦合。M34基線、M1 15.7249% FAIL、44前置及正式限制不變。見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/63f6a43c6cec56b85088d2d460dd442d9623de7d/docs/m0r268_time_window_review.md)。

## 2026-12-14｜M268 共同水流投影：88 個獨立示蹤脈衝（研究旁支）
固定提交 [1772a7fa9908](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/1772a7fa99086a977dfab04f91ede6eddf44d0d0)，分支 `dev/m0r-268-common-projection-88-pulses`。六個研究檔與獨立 Git blob 清單已回讀，原有根清單與 LATEST.json 不修改。原始 M261 2/4 軌跡 SHA256 與出口完全匹配；400→100 格、64 細步相同水流支援，固定退水後海陸遮罩。88來源、每實作2,990,400格步核對、5反例拒絕、兩次科學輸出一致。原細/投影粗/原粗的被動出口6.040174617590/6.021141977165/5.158070618836 kg；相對細格之分布L1含出口由8.835923571134降至2.004960727872 kg。單位濃度精確；抽象脈衝非物理濃度。索引耗時比0.426642、5/5較快，記憶體未測。16個四步時間窗僅供體可用量檢查通過，未完成合併示蹤重播。DNS仍失敗，完整封存/原生Node待補，隔離V8重播；先前兩次檢查失敗及分支名稱衝突已如實保留。未改M34基線、M1 15.7249% FAIL、44前置及正式狀態。下一步比較真正合併時間窗輸運、變水深/乾濕與海域重置，再驗獨立水力收斂；不得以細格水流作為正式粗格求解器。見 [研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1772a7fa99086a977dfab04f91ede6eddf44d0d0/docs/m0r268_projection_review.md)。

## 2026-12-14｜M268 實際海岸共同水流投影（研究旁支）
固定研究提交 [31f2875a5cf2](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/31f2875a5cf268cec7d4a1fd262d1c23ef17aa0f)，分支 `dev/m0r-268-common-projection`，接續共同解析基準。新增4檔逐SHA256回讀，兩輪研究共7檔已納入2845筆清單（SHA256 7591d36fbfdeb2ba3d7a68970a85230c03e7f4012d1f9dabde5a551e2afd405a），清單已回讀。V8 直接核實原始清單與3個來源，factor2/4狀態、收據及水流軌跡雜湊與原始紀錄相同。400→100格投影保持64細步，5632陸格水連續性、32000單位濃度檢查；保留17579跨格細通量及1024雙向父面/步配對。22被動示蹤來源出口粗1.289517654591、細1.510043653712、共同支撐1.505285493777 kg；與先前2×2混合的1.505285492605 kg僅差1172 ng，為直接投影的交叉支持而非全新物理因果。實際海陸遮罩固定，另做人工乾濕/海陸重置與2拒絕控制，非真實移動岸線驗收。兩次科學報告一致，索引比掃描耗時中位比例0.260586、5/5較快，記憶體未測，僅投影診斷。完整20檔批次恢復受工具呼叫上限，原生DNS仍失敗，原生Node及20+12歷史檢查未補；無完整M269。先完成LATEST原恢復順序，再做獨立指定可變水深與動態乾濕邊界、濃度一致性，才評估高階實際海岸輸運。M34正式基線、M1 FAIL 15.7249%、44前置與所有原限制不變，LATEST仍保留原M268封存釘。詳見[研究報告](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/31f2875a5cf268cec7d4a1fd262d1c23ef17aa0f/docs/m0r268_common_projection_review.md)與原始JSON。

## 2026-12-14｜M268 獨立共同水流解析基準（研究旁支，不取代最新封存）
新增研究分支 `dev/m0r-268-common-flow`，固定提交 [b02792b25bab](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/b02792b25babc63266b077343b25f5546be5df14)，三檔已回讀；程式與事前方案 Git blob 和原生實跑版本完全相符。24組全濕週期一維解析平流、4320步/783360格步每種實作、兩次科學輸出一致；整數守恆、非負與界限核對全部通過。256格平滑相對L1誤差 .0068286465→.0002216981，突變 .1268233368→.0526699501。局部融合優化中位耗時比 .94309，記憶體峰值50900→41636 bytes。原生 GitHub DNS 仍失敗，先前公開20檔的完整本地還原與原生 Node 重播仍待補。完整原始 stdout 可由程式重現並與報告 SHA256 核對，本提交只存程式、事前方案、摘要及全部效能樣本。此為固定解析水流而非實際海岸共同水力；不啟用求解器、不修改正式門檻、M1 FAIL 15.7249% 與 M34 正式基線不變。LATEST.json 仍指原 M268 原生補充封存；此旁支獨立保留，不冒稱完整 M269。先完成下方既定恢復，再以細格實際面通量投影到共同父格/時間支撐，驗乾濕及海域重置的水沙一致性後才考察實際 M1。參閱 [研究結果](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b02792b25babc63266b077343b25f5546be5df14/docs/m0r268_common_flow_review.md)。

## 2026-12-14｜M268 原生恢復與事件順序補驗

最新研究提交 `3d51abfe46cc071bd6be5a70de208ea65aec5cad`。M34 + M226–M267 的 43 份 ZIP SHA-256、1178＋3239 筆內部校驗、原始 v0.11 與四份原始 CSV 已核對，4417 歷史檔不變。M265 原生五分段通過，四種正常觀看路徑的權威狀態完全一致；原 TIMEOUT 保留，formal NOT_RUN。前0.25秒固定各解析度水流的泥沙順序對照：原差11.724132406504kg，延後侵蝕入帳差14.655496060935kg，不採用；兩次科學輸出一致，26選定測試通過。原始 M1 FAIL、44前置、正式基線 M34 均不變。六份公開新增檔及清單已回讀（2838項）。新增原生補充封存 `M0R268_native_addendum_DELTA.zip`（25294 bytes，SHA256 c1a164f847c9a6382f75a375927bb2376d31e99601504a2e6414782c958f846a，33項）已在檔案庫回讀。**非完整 M268 封存**：先依 M267 封存鏈，再加入原 M268 公開20檔及本次原生33檔，見 LATEST.json public_checkpoint.native_addendum.archive，勿重複加入六個共用公開檔。原 M268 公開20檔的本地恢復與原生 Node 重播待補（runtime DNS 失敗）；下一步完成之，再考察跨解析度真正共同水流支援，不重複事件順序或調參。

## 2026-12-14｜[M268 海岸出口分時對帳](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/437bb4c2efdadc2354350fd504768de2b680a3e4/docs/m0r268_outlet_review.md)

目前公開檢查點為 `437bb4c2efdadc2354350fd504768de2b680a3e4`，包含下方稽核及新增七個檔案。由 M267 完整封存出發時，使用 LATEST.json 的 public_checkpoint 所列 **20 個**公開新增檔案及目前公開清單。兩次分時報告相同，另 12 項檢查通過。0.6875 秒時泥沙出口差距達 21.986 kg，最後五段抵銷 1.878 kg。按整秒或細時間窗分解，水量項占比變化很大，不據此調整參數。先恢復封存及補驗 M265，後續對照前 0.25 秒的供給格事件順序。M34 基線、M267 私有封存、正式缺口與 M1 失敗不變。

## 2026-12-14｜[M268 公開稽核與輸運對照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/b05e1b94e5321f2800853fc095e391588a3f7a06/docs/m0r268_gap_review.md)

已回讀開發分支 `b05e1b94e5321f2800853fc095e391588a3f7a06`。正式完整基線仍是 M34。最近的完整研究封存鏈仍到 M267，請讀 LATEST.json 的 `work_in_progress.archive` 及 `public_checkpoint`。先核對 M34、M226、M227 至 M267 共 43 包與 1178＋3239 筆校驗。最後一包用下方指定的 12,696 bytes 版本。依 M268 公開清單加入 13 個新增檔，保留 M267 私有清單。本次主機斷線，43 包只核對識別碼、名稱及大小，原生 Python 及私包逐檔複驗待補。

本次核實 183 個公開輸入，完成 26 項准入對照。獨立整數試驗重現 M1e 三個狀態及收據、兩個 M261 水流歷程。原始出口誤差 15.7249% 仍失敗。20 項 JavaScript 檢查通過，兩次報告相同。M265 原生重播逾時仍保留，僅驗過分段合併控制。下一步先補完整還原與分段原生重播，再查共同時間窗的邊界水量及到達時間。原有正式限制及歷史全文保留。

## 最新恢復路徑：M267（2026-12-14）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M267。M267 增量12696 bytes，SHA256 eed508ed43b54ef9fae1be875ee09385647fc13c714585e80e3ec964489689c5，16 筆新增校驗；檔案庫因同名採 M0R267_e018_DELTA(1).zip，已逐位元組回讀。禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3223筆後核對3239筆及合併 SHA256 b7bcadbc7281586ae75833501968c6aaf53d5881a0bde676f9c5970b0f99679b。E018 固定混合濕網格實際T03通量、子步同步與被動泥沙 LOCAL_PASS_FIXTURE_PARTIAL_SCOPE；720步、2880粗細通量、40697核對、23選定測試、兩次科學輸出一致，4非靜止時間細化及6離散參考對照通過。非完整AMR reflux或權威全球整合，formal NOT_RUN。下一步 M268 准入缺口綜合稽核；M34正式基線不變，原始M1 FAIL及M265重播逾時保留。

## 最新恢復路徑：M266（2026-12-14）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M266。M266 增量7960 bytes，SHA256 345d650456c96dc9f4b9bcac2dd648ee09f541d926c9da00877df495807f9382，11 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3212筆後核對3223筆及合併 SHA256 ac2d2d0893754c92dd848e7db2b7b66330eabbd4d692d782d3482c5aea0ee5a7。E017 一層 T01/T05 多格水泥沙重映射 LOCAL_PASS_FIXTURE_PARTIAL_SCOPE，240批轉換、1440個別轉換、37440精確核對、28選定測試、兩次科學輸出一致；碳與正式准入 NOT_RUN。索引方案中位比例1.05406，0/5較快，不採用。下一步 M267 原始 E018 粗細邊界通量及子步同步。M34 正式基線不變，原始 M1 FAIL、M265重播逾時保留。

## 最新恢復路徑：M265（2026-12-14）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M265。M265 增量33990 bytes，SHA256 3a363c4c172cb81362ace42e63f13450e35bbf9c36aa3be951346b988f101786，15 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3197筆後核對3212筆及合併 SHA256 9615bff0c31e1867b9b42d9958930701c4936a3f96dcaf8c44abbe3ccdaa8e8b。E016 四個獨立 civil schema19 世界，44提交、44重送、48版本邊界、1340零殘差核對；首輪權威一致，第二輪完整重播 TIMEOUT，4選定補充測試通過，formal NOT_RUN。短工作量顯示優化中位比例 .85436，完整效能/回歸及記憶體未測；非實際渲染或全球排程。下一步 M266 原始 E017 AMR 細化/合併，再 E018；正式證據所需獨立重播採分段核對，不抹除逾時。M34 正式基線不變，原始 M1 FAIL 保留。

## 最新恢復路徑：M264（2026-12-14）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M264。M264 增量8548 bytes，SHA256 3d4e041810b45c322244866592eb5acab5ef0c0bf1033088e0ad809167b2c0be，12 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3185筆後核對3197筆及合併 SHA256 8a4b05f3ec179723143f6563950d18939d37724d637d0e284019d8b07311ede9。E015 GEO10 固定快照球面/平面選取 LOCAL_PASS_FIXTURE，formal NOT_RUN；1200配對、200穩定ID、21拒絕、34選定回歸，最大重投影誤差4.656e-10 m。非實際渲染點選或權威全球整合。下一步 M265 原始 E016 相機獨立性，再 E017–018。M34 正式基線不變，原始 M1 FAIL 保留。

## 最新恢復路徑：M263（2026-12-14）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M263。M263 增量9496 bytes，SHA256 cdfbd947f4d7ba0587d8caeec9dc36b3ef630aae4f918f1763e6138c261430c5，13 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3172筆後核對3185筆及合併 SHA256 89637b6b6606dad523c76b424b249f5593916206df008c102b03665a55de2297。E014 同點名義球面跨面向量 LOCAL_PASS_FIXTURE，formal NOT_RUN；732接縫邊、48角點、65880向量核對、44選定回歸，未證明權威庫存所有權或跨點傳輸。下一步 M264 原始 E015 球面與平面識別，再 E016–018。M34 正式基線不變，原始 M1 FAIL 保留。

## 最新恢復路徑：M262（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M262。M262 增量16102 bytes，SHA256 56e8a9a8b536ecfcf4053bb4f621d0e9516ca994685672c6d861366d60acd279，18 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3154筆後核對3172筆及合併 SHA256 c89809ad9b8e04f24db127b17094f6332ad4441f99ffc6d998be185d6cef0c07。E013 名義 WGS84 EarthLocal 配對與 PROJ 獨立數值對照 LOCAL_CRITERION_PASS_FIXTURE，formal NOT_RUN；8框架配對、72位移、656核對、7拒絕、42選定回歸。非實測地理精度或權威 ECEF/cosmic 橋接。下一步 M263 原始 E014 球面網格拓撲，再 E015–018。M34 正式基線不變，原始 M1 FAIL 保留。

## 最新恢復路徑：M261（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M261。M261 增量36780 bytes，SHA256 32afdac96c04e263497f0237ebbf0edf06e6a54fdc0c2691550f4e539991e0ed，18 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3136筆後核對3154筆及合併 SHA256 5a42ef6ecad242e1278e570f4d51463c1e484baebe309a23ddfc5cb6ec712c4a。原始 M1 15.7249046% FAIL，27200格步凍結軌跡重播精確；22共同來源脈衝、1760守恆、6參考控制、30選定回歸，被動輸送14.604%差異僅診斷，無獨立可證修正。保留 E005/E006 封閉夾具局部通過及原動態 FAIL；下一步 M262 原始 E013 ECEF/ENU，再 E014–018。M34 正式基線不變。

## 最新恢復路徑：M260（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M260。M260 增量20929 bytes，SHA256 052867f10e2e1016abc329c7de1c29bb83e7a7e08a273a23a45de23a3e8adaca，19 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3117筆後核對3136筆及合併 SHA256 da8b52972d15cfb94b90123e58769484177a7f7ef30723cfbbdf5b209daaeb84。E005/E006 封閉三格坡面 LOCAL_PASS_FIXTURE，原始 M1 潮退收斂15.7249046% FAIL 精確重現；半步18.2994%仍FAIL，81700格步收支核對、47選定回歸，formal NOT_RUN。下一步 M261 凍結水流軌跡、定位泥沙輸送差異，保留失敗；無可行新證據則轉 E013–018。M34 正式基線不變。

## 最新恢復路徑：M259（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M259。M259 增量14781 bytes，SHA256 10177ea70b7ce6a9c5504464dd925de39ed86aa1a77ccb44d95f7fd14f415aed，16 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3101筆後核對3117筆及合併 SHA256 9beaf11d98a7b4ce9236621b30c85f9969ec7694cfb253658c8a16ed9e7659fa。E004 WGS84 名義徑向立方橢球面積 LOCAL_CRITERION_PASS_FIXTURE、formal NOT_RUN；8190格、2046父格加總、24獨立積分、42選定回歸。非原生權威幾何或地形實面積。下一步 M260 原始 E005/E006 水泥沙守恆與侵蝕沉積，先重現 M1 原始收斂 FAIL，不改門檻。M34 正式基線不變。

## 最新恢復路徑：M258（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M258。M258 增量18450 bytes，SHA256 3f690f7f034dd990aa69ce8fb7060667787a307b621b67283669f3c9ae993d90，15 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3086筆後核對3101筆及合併 SHA256 63bba89a001eddcc58491909619fc83bcc88c66c51e7c7cc07d9056c87942803。E002/E003 原生固定地形與指定海面 LOCAL_CRITERIA_PASS_FIXTURE、formal NOT_RUN；2世界、18提交與重送、194精確核對、8拒絕、32選定回歸。合成開通道僅純海域遮罩；未取得權威地形編輯或完整海洋水量耦合。下一步 M259 原始 E004 全球格網面積，保留 M1 原 FAIL 及 M0 缺口。M34 正式基線不變。

## 最新恢復路徑：M257（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M257。M257 增量19533 bytes，SHA256 225a2482d6cc49b472afd83aa5b642f54bfc4f010de284af184219120fc7b842，20 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3066筆後核對3086筆及合併 SHA256 7fcc68f7ea26df9ad8c25b984362a97e5ee17c10ec0c62ea8d7d2e9054cd2a65。LC07 本機核心 socket syscall 拒絕及低資源 LOCAL_PASS_FIXTURE、獨立主機 BLOCKED、formal NOT_RUN；4配置、每配置7核心探針、單CPU/128MiB位址空間、21選定回歸。未取得完整網路命名空間或獨立主機，下一步 M258 原始 M1 E002/E003 海洋連通與單調性，保留 M1 原 FAIL 及所有 M0 缺口。M34 正式基線不變。

## 最新恢復路徑：M256（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M256。M256 增量17351 bytes，SHA256 94ca928f4df12ee0f4f2356d6d6386ec935e5347d60702197be50e6f70f9e80d，19 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3047筆後核對3066筆及合併 SHA256 dfeda3a65500a90888ec79549c4fe847847b8e973652f4ec0ba0fd143308cf50。E284 原生靜態投影錨定合成移動房間 LOCAL_PASS_FIXTURE、完整框架權威 PARTIAL、formal NOT_RUN；2世界、4提交與重送、6快照、756精確核對、28拒絕、39選定回歸。原生移動框架未啟用，下一步 M257 原始 LC07 乾淨環境/缺依賴/離線/低配，區分本機隔離及獨立主機證據。M34 正式基線不變。

## 最新恢復路徑：M255（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M255。M255 增量15948 bytes，SHA256 b24bc2781089b1eb0734ac62c6294beb43724f8d93ccd233e0ff9d8cd1c996ec，18 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3029筆後核對3047筆及合併 SHA256 a77e3f4a3f050f778d980f9668c24331d969da3873178ef5609d6506db4668a8。E283 原生回執唯讀合成深時間映射 LOCAL_PASS_FIXTURE、完整原生深時間排程 PARTIAL、formal NOT_RUN；2世界、10提交與重送、232精確核對、92拒絕、39選定回歸。原生時鐘仍為0–2ms，不能冒稱宇宙演化；下一步 M256 原始 E284 相對框架精度，再 LC07。M34 正式基線不變。

## 最新恢復路徑：M254（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M254。M254 增量23975 bytes，SHA256 33aef583a05c41db715913c3bfe96fdad8002c44e44e81f36af476e473d8ead3，18 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在3011筆後核對3029筆及合併 SHA256 35f5790634d5cdf774174ef3e8e4dca0753524faf85a6cf97c3c628f3da17db9。E281 有界歷史來源優先序 LOCAL_PASS_FIXTURE、完整語義及權威整合 PARTIAL、formal NOT_RUN；23映射含2新增F01、73原始來源核對、23雙向差異、276拒絕、21選定回歸。下一步 M255 原始 E283 深時間範圍及序列化；保留缺失獨立歷史封存及所有既有缺口。M34 正式基線不變。

## 最新恢復路徑：M253（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M253。M253 增量18937 bytes，SHA256 b2706eea6e0741739e3276666119bb80cdb1980954a99b2a44707e26b473d55f，20 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在2991筆後核對3011筆及合併 SHA256 ace5ebfde4f505b70daf1db2993d742f967f16a92f638e14a96eb4dcb3ddb9d5。E049 原生 HYD/CIV 有界分區 LOCAL_PASS_FIXTURE、完整並行 PARTIAL、formal NOT_RUN；4世界、60提交、1340零殘差核對、4真實執行緒重疊觀察、4故障回滾、28選定回歸。下一步 M254 原始 E281 來源優先序；保留 M250/M252 及完整並行缺口。M34 正式基線不變。

## 最新恢復路徑：M252（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M252。恢復須選取真正根目錄 SHA256SUMS.txt，不能誤用內嵌歷史證據清單；上一輪錯誤已保留。M252 增量 18377 bytes，SHA256 2aaeda706473978ef3103b3941a0e20ece6495e82c9880248d96408194c1c644，19 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，接在2972筆後核對2991筆及合併 SHA256 0dc7eae18f57b1fa8bafa9110a9d4ecf31f06ed684f0bf326dbd9a45c31575ff。E048 固定雙權威模組延遲循環 LOCAL_PASS_FIXTURE，完整排程 PARTIAL、formal NOT_RUN；3種策略、6世界、18提交、120拒絕觀察含18故障回滾、38選定回歸。下一步 M253 原始 E049 並行可重現，保留一般循環、完整封包及入口部署缺口。M34 正式基線不變。

## 最新恢復路徑：M251（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M251。M251 增量 123254 bytes，SHA256 e15c77858d9d85e80546729620f75291f263ea424b9b48b2e263d768897782d6，16 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2956筆後核對2972筆及合併 SHA256 67bdc02e02dd22219a812dbf5bd2494bf3149326767acac0ce1b7229c06582a5。E047 同一 native schema19 世界四帳本整合 LOCAL_CRITERION_PASS_FIXTURE，670項精確殘差核對、22次重送、50項選定回歸，formal NOT_RUN；下一步 M252 原始 E048 排程與依賴循環。保留 M250 完整入口部署/原封包持久化缺口，M34 正式基線不變。LATEST.json 的舊遞迴歷史改為固定舊 handoff 提交 9d6853192b9fdd27d903d21006075460aeee09d3 的 JSON 路徑引用，原歷史仍完整可讀，不影響封存鏈。

## 最新恢復路徑：M250（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M250。M250 增量 30189 bytes，SHA256 9f32bf71e9fd2300fd124e8b5a5a32e1e9c0276228af1e9dcf168895cabdcf22，34 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2922筆後核對2956筆及合併 SHA256 9fbfaa378b0b10dda8561b7b0d82f021a738261229d31a059393a04e7fbf6775。E041/E046/E282 版本化受控入口 PASS_FIXTURE、全系統部署 PARTIAL、formal NOT_RUN；102 次攔截、28 項選定回歸，索引查詢已納入候選入口。下一步 M251 E047 原始跨帳本整合；保留舊入口部署與完整封包持久化缺口。M34 正式基線不變。

## 最新恢復路徑：M249（2026-12-13）
依准入優先章程及 LATEST.json 核對 M34、M226 和 M227–M249。M249 增量 23818 bytes，SHA256 5eff0d873c6bb1e2075e1f93abd9bb45efe7ed852ca706873f5f79d7dc216c38，27 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2895筆後核對2922筆及合併 SHA256 affcad578b01673442520b3a48943623cfa294d31f354aae029b1d5e9ba9b212。E041/E046/E282 受信任轉接器限定情境 PASS、完整入口 PARTIAL、formal NOT_RUN；72 項分批回歸通過，原始 SQLite 警告重現並新增明確關閉連線的版本化修正測試。下一步 M250 優先強制模組入口相容性整合；M34 正式基線不變。

## 最新恢復路徑：M248（2026-12-13）
依使用者確認的准入優先章程 docs/ADMISSION_FIRST_POLICY.md，依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M248。M248 增量 55382 bytes，SHA256 0796d77d52468921b3436898b2c2ab6d2514862b2216fe45a80b56206e44b1ea，18 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2877筆後核對2895筆及合併 SHA256 045d8cc4196fb3be0e4b84ebaa43363fc172ac35d57bd647b1b924b0d16e66eb。E009/E010/E088/E290/E291 本機特定情境 PASS、formal NOT_RUN，112 項選定回歸通過，SQLite 未關閉連線警告保留待查。下一步 M249 原始 E041/E046/E282 權威模組相容及寫入所有權；M34 正式基線不變。

## 最新恢復路徑：M247（2026-12-13）
使用者確認工程重心逐步轉回正式准入；先讀研究提交的 docs/ADMISSION_FIRST_POLICY.md，再依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M247。M247 增量 50595 bytes，SHA256 d3a5e8a7c362d847fd7022660fb0fdf8b85312a5954fa2e4fc9d4e9017d6473e，19 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2858筆後核對2877筆及合併 SHA256 c5e4f5bc6229b5abc9aef81ef8c39b8b6a239e6bcb364a67c67720ab5499750f。E088 原始本機數值條件 PASS，formal NOT_RUN；下一步 M248 准入優先整合回歸，M34 正式基線不變。

## 最新恢復路徑：M246（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M246。M246 增量 25806 bytes，SHA256 e7765d3f7e4835b679fe8b9294518ff8b32d07325879b28788857233b9f41ab5，21 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2837筆後核對2858筆及合併 SHA256 83b325da3eac6784cede789d7620a01d2b6b7f6daf56e2f08f10b0f9da54ac8c。下一步 M247，M34 正式基線不變。M246 原始 M1 15.7249% FAIL，異質指標不可替代正式准入。

## 最新恢復路徑：M245（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M245。M245 增量 19210 bytes，SHA256 800c8328552816ce0bc6bd4793ea85b81af803ab5cec81a1228dc785080827e3，22 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2815筆後核對2837筆及合併 SHA256 a1e38c2c5499f5aa74b8df7497d79a47998de7beff78cd378585185c27586f93。下一步 M246，M34 正式基線不變。M245 飽和河床有界靜態診斷不代表動態水流或地形反饋准入。

## 最新恢復路徑：M244（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M244。M244 增量 14562 bytes，SHA256 34d51251cadc4735dd260bf1fb3fd1a32effbb5e0a906be1d98c1229fdbc7e1d，17 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2798筆後核對2815筆及合併 SHA256 cf8e4a8a60281aa40a66f3b994efaa3281ebcbd1a9006fe558250f2643aa6f8d。下一步 M245，M34 正式基線不變。EGM96 診斷不代表 EGM2008 或 ETOPO2022 准入。

## 最新恢復路徑：M243（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M243。M243 增量 51105 bytes，SHA256 b45e6f8940094921fdc9a814824393a43d7566ee8ea3d9dee6fc63ed5aac5588，15 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2783筆後核對2798筆及合併 SHA256 ab644a08040da13cb5089fba3aa8a37cfcb390210683403103e70ddc07dc3480。下一步 M244，M34 正式基線不變。

## 最新恢復路徑：M242（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M242。M242 增量 192965 bytes，SHA256 6333d50896289b048dcd52afd530e2ad3333bfea89202a6470b758c1c0a3e3a9，17 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2766筆後核對2783筆及合併 SHA256 f510a8ee617bee47ef957f367f89d6729faa95a528cd5705ab0ea4aff7095d7a。下一步 M243，M34 正式基線不變。


## 最新恢復路徑：M241（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M241。M241 增量 60273 bytes，SHA256 4afd5c12e9c4e20a907f642ad3e51c1953055783db46982588a5f740dcbcb634，11 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2755筆後核對2766筆及合併 SHA256 8bffe3835ff2024a8184f748ad87cdbb7d08311705312755281e6a961ae2bf2f。下一步 M242，M34 正式基線不變。


## 最新恢復路徑：M240（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M240。M240 增量 13165 bytes，SHA256 20d37217e8446381c000467c98037acfe049e7aebcade462aa08753980b8bc70，14 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2741筆後核對2755筆及合併 SHA256 c19f43d3f8d65486dec1cb8c0631d619de41206bc193aa75e42fe3313bd43921。下一步 M241，M34 正式基線不變。


## 最新恢復路徑：M239（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M239。M239 增量 47886 bytes，SHA256 9132dfd265d6b440dbf251bd5b61222a9123b25070dc06aaa4c5968a40aca3b4，16 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2725筆後核對2741筆及合併 SHA256 d8b4b088042fb17930c0375be698fc7cad521b57c16f36241e9cfdbe92ef1e8a。下一步 M240，M34 正式基線不變。


## 最新恢復路徑：M238（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M238。M238 增量 23657 bytes，SHA256 8b09cdfb672b241e4f1b5e3c469dc3f4c47b6158545e756881fca0e4dd6de4c2，31 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2694筆後核對2725筆及合併 SHA256 813963fb150744a171da70a6b55a8355fb3eee892e114c3874ff947e37453d48。下一步 M239（第14批暫定523），M34 正式基線不變。


## 最新恢復路徑：M237（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M237。M237 增量 304970 bytes，SHA256 441b23d2f15619c8efce4fa7d088097dd066f9c752d9b4c6336a81366c4e2f85，12 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2682筆後核對2694筆及合併 SHA256 5a39cbd4fba64cb27c427df0fa4111d66b320736193b8f8eb7d37dabc3a1d453。下一步 M238，M34 正式基線不變。


## 最新恢復路徑：M236（2026-12-13）
依 LATEST.json 最新封存鏈核對 M34、M226 和 M227–M236。M236 增量 14737 bytes，SHA256 99dc0e5bbd3c4e60be6969eca7920e500b717c0a6489a7367f30a745f756d262，16 筆新增校驗；禁止覆蓋，排除根清單與 DELTA_RESTORE.json，將增量清單接在2666筆後核對2682筆及合併 SHA256 7b48e4e6d5d15531e9bda721b4e70fed54c003f16b0baad2cb3ba5a12158d547。M236 新增 ZIP 前置檢查為可選工具，不取代原本恢復驗證。下一步 M237，M34 正式基線不變。


## 最新恢復路徑：M235（2026-12-13）
依 LATEST.json 最新封存鏈，核對 M34、M226 及 M227–M235 增量。M235 增量 199478 bytes，SHA256 5f5e146adcc8364da9d8554c3cff364b8a9151211e0ad61b4586512df121489a，15 筆新增校驗；不覆蓋舊檔，排除根清單與 DELTA_RESTORE.json。將 M235 清單接在 M234 的2651筆後，核對2666筆及合併清單 SHA256 17923d1b3862c65c09a85bd46e8b8da8057e0183c813db69bc80c233fe48640b。下一步 M236，歷史保留，M34 正式基線不變。

固定公開入口：https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/handoff




## 最新恢復路徑：M229 三增量封存（2026-12-13）
先依下方 M228 路徑核對 M34、M226、M227、M228 各自外層及內部雜湊，取得2571筆補充清單；再獨立核對 M0R229_ellipsoid_DELTA.zip（26221 bytes，SHA256 eefe7a06f20daced2bf2c33ac7737529245340d0817d2b3c70468c94370fb2e1）及14筆新增內部校驗。只疊加14份列明新增檔，禁止覆蓋，排除根清單及 DELTA_RESTORE.json；將新增清單接於 M228 合併清單後，核對2585筆及合併清單 SHA256 9a036ef8e8a8c17a2e0c9e83d5a7716d4157814e9ec1fd9987e5386c4bf7718e，再合併獨立 M34。下一步 M230；以 LATEST.json 最新封存鏈為準，歷史檔案不刪除。

## 最新恢復路徑：M228 雙增量封存（2026-12-13）
目前以 LATEST.json 的 work_in_progress.archive 為準。依下方 M227 例外先核對 M34、M226、M227 DELTA，得 2533 筆補充清單。再獨立核對 M0R228_batch12_DELTA.zip（54813 bytes，SHA256 d031b8a358dcab39d4a4a884bc46ed5a549644bd134070e3024d8b3018502141）及38筆內部雜湊，只疊加列明的38份新增檔（排除根清單與 DELTA_RESTORE.json，禁止覆蓋原有路徑），將 M228 清單接在 M227 合併清單後。核對2571筆及合併清單 SHA256 93f4fb98a947130957e707f825dc7e1eb9823febec36c622f2a86bb1c65865f3；再與獨立 M34 基線合併。此路徑已核對讀回增量與本地內容，保留所有歷史檔案。下一步 M229。若後續版本封存指標更新，優先遵循最新明示鏈條。

## 目前恢復例外：M227 增量封存（2026-12-13）
因使用者檔案庫容量上限，M227 完整累積包未能保存於檔案庫，沒有刪除舊檔。LATEST.json 的 work_in_progress.archive.kind 為 VERIFIED_INCREMENTAL_DELTA_REQUIRES_PARENT_CUMULATIVE。先核對 M34、M226 完整累積補充包及 M227 DELTA 外層雜湊，各自獨立解壓並核對 1178、2522、11 筆內部雜湊。將 M227 的11份新增檔疊加到 M226（不複製 DELTA_RESTORE.json 或根校驗清單，不覆蓋原有路徑）；將 M227 清單接在 M226 清單後，核對合併清單 SHA256 d1035ae59e3bff524683fc6eb53d7e9f448b7ba1f7a76c1fa9c1e1060f9c16c7 及2533筆雜湊，再照常與 M34 合併。此路徑已實測與本地完整累積包逐檔一致。若未來 archive.kind 回到完整累積封存則按原規則。不得以此容量例外降低驗證或刪除歷史；未確認新的容量前優先小增量或 Git 已核實證據保存。

## 必讀：分段執行及中斷恢復

使用者已確認 [小步實作、分段驗收與持久化接續章程](INCREMENTAL_EXECUTION_POLICY.md)。每輪先按章程限制上下文、分段實作與測試、即時保存、先正確後優化、適時輪轉及分段發布；不得以減少工具工作量為由省略完整性或科學驗收。當前工作仍以 LATEST.json 頂層 next 為準。

## 從完整版本接回正在研究的版本

先打開同一個 `handoff` 提交的 [LATEST.json](LATEST.json)。`latest_verified` 指向完整基線，`work_in_progress` 指向最新已發布研究，頂層 `next` 是目前下一步。舊 `local_checkpoint` 的下一步按當時狀態解讀。

1. 取出兩筆記錄各自的 `archive`，分別核對檔名、大小與外層 SHA-256，對照兩個完整 Git 提交。
2. 解壓到兩個空目錄，各自在原目錄用根目錄的 `SHA256SUMS.txt` 核對全部列項。把兩份清單與對應版本分開保存。
3. 在第三個乾淨目錄放入完整基線，再疊上最新累積補充包的內容，將兩個根清單留在各自的來源目錄。如碰到其他同名路徑，先核對兩者內容與對應提交，再決定如何合併。GitHub 公開樹使用自己的清單。
4. 讀最新 WIP 的研究審查、原始樣本與 [WORK_IN_PROGRESS.md](WORK_IN_PROGRESS.md)，按頂層 `next` 接續。

2026-12-11 核對樣例：M0R34 完整包有 1,178 筆內部校驗，M0R101 累積補充包有 869 筆，兩包唯一的同名路徑是根目錄的校驗清單。還原 M0R101 只需這兩包。公開樹另有五份早期狀態說明與兩份證據摘要，依固定提交取得。

本 ZIP 內的快照不是永遠最新；先讀 handoff 分支的 LATEST.json，再讀 WORK_IN_PROGRESS.md。不要依分支名稱大小、聊天時間或文件名稱猜最新版本。若連線失敗，使用最後已核對的完整 ZIP，清楚標明離線與落後風險。
原始規格：guidance/Dynamic_Earth_Engine_v0.11.zip（SHA256 2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99）；完整原始 ZIP 保留，先閱讀 05_Continuation.md、README、73/78、75/76/77/79 及 OPT01–10，按本階段回讀相關科學規格。不要用本摘要取代規格。公開版本可能只含程式及公開證據；原規格 ZIP 與完整證據另在使用者檔案庫。
恢復順序：1. 核對固定入口記載的完整 Git SHA；2. 找到同版本 ZIP 及外部 SHA256，核對內部 SHA256SUMS.txt；3. 讀 gate review、fixture、raw logs、尚未完成的工作；4. 在乾淨副本補測/接續，不改歷史；5. 每個安全小節點先保存可復現源碼、命令、狀態與原始輸出，再提交版本、讀回核對，最後原子更新 handoff 指標。不得將未測試、未發布或不完整結果冒充完成。無法找回的未持久化內容只能重做最小缺段。
本專案獨立於自成之境，不改 main 或其他 repo，不啟用付費算力。原 331 E、13 PLAY NOT_RUN；E299 BLOCKED，M1 15.72% 未通過。SHA256 證明內容一致而不是科學驗收或身分簽名。

永久規則（使用者 2026-12-09 確認）：每輪必須保留 handoff 固定入口，不得刪除、覆蓋歷史或將尚未驗證的 WIP 標為 latest_verified。更新指標採預期父提交校驗，不強制推送；先保存小階段來源、測試原始輸出及封存校驗，驗證後再推進。此規則不保證未存檔的工作可恢復。

2026-12-09 使用者確認後續螺旋式開發，詳見 DEVELOPMENT_DIRECTION.md：60% 物理、30% 微型世界及地圖、10% 基礎工具；先求小而完整，再求大而精確。保留原始規格、科學驗收及依賴，不以診斷地圖冒充放行。

2026-12-09 現實觀測比對要求已增補至 DEVELOPMENT_DIRECTION.md；每次真實性聲明須依資料來源、適用域與獨立驗證證據，不以合成守恆代替實地驗收。

2026-12-09 使用者確認宏觀統計約束與多尺度物理驗證原則，見 MACRO_VALIDATION_PRINCIPLES.md；先查閱再進行任何真實性校準或驗收，保留原始資料、分層/排除理由與獨立驗證。

2026-12-09 使用者確認保留自主核心、借鑑成熟科學模型，詳見 SCIENTIFIC_MODEL_REUSE.md；先讀取方法/授權/比較規則，不得以外部求解器取代權威核心或跳過驗收。

2026-12-09 難題暫緩及回訪規則見 BLOCKER_ROTATION_POLICY.md；三次有效嘗試後評估轉移，保留阻斷與回訪條件。


2026-12-10 使用者確認避免重複開發及恢復水流研究：見 REUSE_AND_WATER_RESUMPTION.md。先盤點既有證據，從 M0R36 W01 有限通過接續 W02 非平坦河床靜水平衡；歷史暫緩紀錄保留，此次同意僅解除研究暫緩，不代表正式啟用。真實 DEM 下載另行安排。


2026-12-10 使用者確認局部四三角形混合水動力網格長期研究方向，見 HYBRID_WATER_MESH_POLICY.md。先接續 W04 Cartesian 時間步及極淺水阻斷；三角形幾何、通量與動態細分須獨立驗收，不全域細分、不重複開發。


2026-12-10 使用者確認洪水後方動態合併工程規則，見 HYBRID_WATER_MESH_POLICY.md；守恆、能量差、滯後/緩衝、重新細化、三方案實測比較列為長期研究驗收要求。尚未實作或制定數值門檻。W04 六缺口狀態已依 M0R58 更新，下一步 Thacker 動態岸線，不重做已通過 Ritter 案例；混合網格 T01–T07 保留獨立依賴。


2026-12-10 使用者確認可演化立體地形工程 GEO01–10，詳見 EVOLVING_TERRAIN_POLICY.md。當前優先 GEO01，原 W04 OPEN 及後續補驗順序保留；渲染三角形與物理三角形獨立，合成地形非真實地球。


2026-12-10 使用者確認 GEO02 多地塊共同保守重構研究；M0R67 已有界離線補驗，平衡方案 3/4 局部通過但未採用，失敗保留。下一步 GEO03，詳見 LATEST.json、WORK_IN_PROGRESS.md 與 EVOLVING_TERRAIN_POLICY.md；GEO05/06 再研究不對稱保護與局部效能。


2026-12-10 M0R68 GEO03 地表材質遮罩已完成有界唯讀補驗，未啟用 runtime；下一步 GEO04 河湖海岸顯示幾何，W04 OPEN 保留。詳見 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-10 M0R69 GEO04 水面裁切與存量擬合有界通過，固定海平面與存量差異保留；下一步 GEO04 連通水體及水位/體積一致性補驗，再進 GEO05。W04 OPEN，未啟用 runtime。


2026-12-10 M0R70 GEO04 連通水體共同重構有界診斷通過，指定海平面差異、每格顯示偏差及外部接觸保留；使用者確認補驗後進 GEO05 相機與顯示 LOD。W04 OPEN，未啟用 runtime。


2026-12-10 M0R71 GEO05 相機距離滯後及無損顯示 LOD 有界通過；崎嶇地形零減面保留，下一步 GEO05 有界近似與跨地塊補驗，再進 GEO06。W04 OPEN，未啟用 runtime。


2026-12-10 使用者認同遠景刪減顯示微細幾何；M0R72 GEO05 跨格有界 LOD 離線診斷通過，未採用近似 runtime，不刪權威物理；下一步 GEO06 局部更新/依賴失效及 LOD 快取。W04 OPEN。


2026-12-10 使用者確認相機獨立世界演化、物理活動/誤差驅動精度、守恆、共同時間與重返視角不重置；先讀 CAMERA_INDEPENDENT_EVOLUTION.md。M0R73 GEO06 局部顯示更新及 LOD 快取有界通過，全球排程未實作；下一步 GEO06 依賴閉合/原子顯示發布補驗，再進 GEO07。W04 OPEN。


2026-12-10 M0R74 GEO06 六層依賴及相機獨立有界補驗通過；完整第二次重演逾時，未冒稱完成，歷史子集重演一致。下一步 GEO07 文明地理；W04 OPEN、全球排程未實作，未啟用 runtime。


2026-12-10 使用者建議參考人類歷史與遊戲；M0R75 GEO07 土地、村落、道路與交通唯讀投影有界通過。歷史驗證與遊戲操作研究分離，不直接當物理定律，不複製專有資料。下一步 GEO07 明示行政/實際控制/爭議證據與同版本整合，再進 GEO08（DEM 阻斷仍在）。W04 OPEN。


2026-12-10 M0R76 GEO07 明示行政/控制/疆域證據及八層同版本發布有界通過；使用者確認多層權利可重疊及演化。下一步 GEO08 重用既有 DEM 接口與獨立驗收，真實 DEM BLOCKED_NETWORK 不冒充完成；之後 GEO09。W04 OPEN。


2026-12-10 使用者建議公開地圖先建球形及大陸輪廓；M0R77 GEO08 已用本地真實公開海陸資料建立5°/2°名義球體、有界驗收通過，非高程或地質板塊。直接下載仍受阻，真實 DEM BLOCKED_NETWORK；下一步 GEO09 全球顯示索引/層級及效能，再進 GEO10，保留回訪。W04 OPEN。


2026-12-10 M0R78 GEO09 全球10°/2°父子顯示網格與索引有界驗收通過，非物理AMR，未正式啟用。下一步 GEO10 全球/局部整合，保留真實 DEM BLOCKED_NETWORK、板塊 NOT_RUN、相機誤差和正式效能缺口；W04 OPEN。


2026-12-10 M0R79 GEO10 全球/局部座標、識別與同時間顯示快照有界通過；GEO01–10 首輪顯示研究已達整合，GEO08部分完成。下一步盤點整合缺口後回 W04 M0R64 原獨立乾濕收斂及後續補驗，依60/30/10螺旋，不改科學準入、不啟用 runtime。


2026-12-10 M0R80 GEO01–10 整合缺口稽核及 W04 獨立乾濕收斂：Ritter 時空、Thacker 空間通過，Thacker 時間非單調未通過；23/23 選定程式測試不等於物理放行。下一步 M0R81 診斷時間收斂，先正確後優化；W04 OPEN，原阻斷與正式驗收保留。


2026-12-10 M0R81 Thacker 時間收斂診斷：三種參考仍失敗，原求解器不變，分支差異非因果證明。使用者同意適時轉向，暫緩同質試錯；M0R82獨立完整2D岸線診斷，W04 OPEN，不放行、不降低門檻。


2026-12-10 M0R82 真正二維圓形移動岸線有界驗收通過（兩相位、三網格、四分之一週期、90°格網對稱）；聯合收斂不解除M0R81獨立時間FAIL。下一輪M0R83獨立G1動態儲水反演及守恆通量診斷，W04 OPEN，先正確後優化，不正式放行。


2026-12-10 M0R83 G1 儲水反演及明示流速水量交換有界通過，解析完全淹沒反演局部優化；非完整SWE、未求解壓力動量。下一輪M0R84獨立極淺水/熵/實際SWE限制器診斷，W04 OPEN，保留原失敗與正式依賴。


2026-12-10 M0R84 本地研究檢查點已保存於使用者檔案庫並逐位元讀回，見 LATEST.json 的 local_checkpoint；原 remote WIP M0R83 與 latest_verified M0R34 不變。先恢復、核對並發布 M0R84 原始碼/證據，再轉 W04 持久權威橋接；不重做成功案例、不將單階段 cap 認成已接受 RK2 cap。W04 OPEN。


2026-12-10 M0R84 遠端 WIP 已發布且讀回核對，原 7 份新增檔案完整、1452 blobs/1451 manifest。下一步 M0R85 W04 持久權威橋接；M0R34 latest_verified 不變，W04 OPEN。


2026-12-10 M0R85 W04 隔離持久橋接有界通過，33/33 選定測試、真實子程序中斷前後恢復；非 schema19 原權威整合。遠端與檔案庫均讀回，下一步 M0R86 整合缺口與權威接口映射，然後依原依賴轉向可獨立研究的 W/T 項目。W04 OPEN，未啟用 runtime。


2026-12-10 M0R86 已完成實際 schema19 唯讀權威接口稽核，14筆回執逐格水量與總水/固體帳本一致，29/29選定測試；週期 SWE 候選直接替換 BLOCKED_INCOMPATIBLE。W04 OPEN，下一步 M0R87 T01 獨立混合網格幾何與法向量，先重用既有幾何，不跳過 T02–07 依賴或啟用 runtime。


2026-12-10 M0R87 T01 正方形/四三角形平面混合幾何、共享邊法向量有界通過，21組、24/24測試；非物理通量或動態AMR。下一步 M0R88 T02 獨立任意方向通量旋轉，W04 OPEN，未啟用runtime。


2026-12-10 M0R88 T02 任意方向平床通量旋轉及共享符號有界通過，9600配對、23/23測試；未執行時間演化，未啟用 runtime。下一步 M0R89 T03 隔離平床混合界面守恆交換與CFL/非負診斷，W04 OPEN，原依賴保留。


2026-12-10 M0R89 T03 固定平床混合網格一階動態守恆交換有界通過，16組80步、1748次混合界面交換、29/29選定測試；未正式啟用。下一步 M0R90 T04 同物理條件之精度、方向、成本與獨立參考收斂比較；W04 OPEN，原依賴及失敗保留。


2026-12-10 M0R90 T04 平床同物理精度/成本比較部分通過：18組、兩種評估區域各5/6收斂序列通過、純正方形0度動量非單調FAIL保留；35/35選定程式測試，局部細化成本實測。下一步 M0R91 T05 獨立守恆細分/合併映射，不正式啟用動態AMR，W04 OPEN，原依賴保留。


2026-12-10 M0R91 T05 獨立守恆細分合併映射有界通過，100隨機細分/100往返/100異質合併、40/40選定測試；水/雙向動量/泥沙/固體/餘數精確，能量差入帳並限制。未啟用動態AMR。下一步 M0R92 T05 滯後與活動/誤差/預測緩衝獨立策略測試；T04 FAIL、W04 OPEN及所有原依賴保留。


2026-12-10 M0R92 T05 合成策略/守恆映射乾跑有界通過：100組緩衝比對、700決策、70細分35合併、47/47選定測試；預測與狀態為獨立合成輸入，非真實洪水預報。下一步 M0R93 獨立同步拓撲與T03狀態接口演練，無新證據則轉T06可獨立前置研究；T04 FAIL、W04 OPEN，未啟用runtime。


2026-12-10 M0R93 T05 實際T03水流狀態同步細分/合併接口有界通過，8組96步、56守恆映射、54/54選定測試；指定拓撲非自主預報，浮點轉換殘差明示。下一步 M0R94 T06 獨立泥沙守恆輸運前置研究，先重用既有程式；T04 FAIL、W04 OPEN，未啟用runtime。


2026-12-10 M0R94 T06 實際T03界面懸浮泥沙守恆輸運有界通過：20組108步、5917非零泥沙交換、1454混合界面、77/77選定測試。完整帳本在累積封存，公開重現程式與雜湊。下一步 M0R95 T06 獨立有限河床侵蝕/沉降與面積感知質量高度映射；T04 FAIL、W04 OPEN，未啟用runtime。


2026-12-10 M0R95 T06 有限河床局部侵蝕沉降及質量高度映射有界通過，28單元、4/4解析時間收斂序列、84/84選定測試；指定合成侵蝕速率，未校準或回饋水流。下一步 M0R96 實際T03水流上的水平泥沙輸運與局部交換獨立耦合，固定水力幾何/診斷高度；T04 FAIL、W04 OPEN，未啟用runtime。


2026-12-10 M0R96 T06 實際T03水流、M94泥沙與M95局部交換單向耦合有界通過：16組59步、91/91選定測試、固體精確守恆。131個顯式不安全觀測保留，另驗半隱式候選，非極淺水精度證明。下一步 M0R97 剪應力侵蝕與地形回饋准入稽核，僅有新假設才繼續，否則轉T07獨立成本；T04 FAIL、W04 OPEN，未啟用runtime。


2026-12-10 M0R97 T06 剪應力驅動侵蝕獨立候選有界通過，16組59步、2040侵蝕、98/98選定測試；309極淺觀測未適用。非平坦靜水兩負控制證實直接平床接入不安全，地形反饋BLOCKED。下一步 M0R98 T07 獨立成本/記憶體與精確有理數增長測試，不提前整合。T04 FAIL、W04 OPEN，未啟用runtime。


2026-12-10 M0R98 T07 精確帳本無損串流及成本診斷有界通過：7組科學重演、106/106選定測試，八步最大分母16728 bits；記憶體追蹤峰值8039255->4935279 bytes，冷暖各3/5較快，無普遍加速宣稱。首輪Y索引偏差保留並完整重跑。下一步 M0R99 獨立固定量化單位固體共享界面帳本，精確整數守恆及誤差預算比較，不提前放行。T04 FAIL、W04 OPEN，地形反饋BLOCKED。


2026-12-10 M0R99 T07 固定量化固體帳本本地檢查點已保存且逐位元讀回：14組64步、114/114選定測試、整數質量殘差0，兩個預設誤差門檻通過；仍非物理等價，未發布遠端程式。先按 LATEST.json local_checkpoint 恢復並發布讀回，remote WIP M0R98 與 latest_verified M0R34 不變。W04 OPEN、T04 FAIL、地形反饋 BLOCKED，未啟用runtime。


2026-12-10 M0R99 遠端 WIP 已發布，8份新增公開檔案逐一讀回 Git blob 雜湊相符；1582 blobs/1581 manifest，原始14份壓縮帳本在累積封存。下一步 M0R100 長時量化偏差及餘數回饋；正式 M0R34 不變，W04 OPEN、T04 FAIL、地形反饋 BLOCKED。


2026-12-10 M0R100 合成長時餘數回饋研究已發布並讀回，四場景各10000步、三方案120000步評估、121/121選定測試，整數守恆殘差0，無重置條件下累計通道誤差小於一量化單位。固定分母非任意水流係數，未啟用。下一步 M0R101 轉實際T03固定拓撲大網格及精確帳本同範圍效能剖析，不反覆合成量化研究。M0R34正式核實不變；W04 OPEN、T04 FAIL、地形反饋 BLOCKED。


2026-12-10 M0R101 實際 T03 固定混合網格效能與等價性研究已發布讀回；八組水流/三組精確耦合，各四步，最大10240單元16512界面，125/125選定測試。候選索引未穩定加速，不採用。下一步 M0R102 同輸出範圍精確帳本序列化診斷，有具體效益才優化，否則轉向獨立工程。M0R34正式核實不變；W04 OPEN、T04 FAIL、地形反饋 BLOCKED。


## 2026-12-11 全球效能與可演化自然長期研究
使用者確認保留大氣/氣候/水文/侵蝕/地質及全部預定自然文明現象，允許研究物理降階、動態多精度、事件驅動及全引擎優化。先讀 [PLANET_PERFORMANCE_POLICY.md](PLANET_PERFORMANCE_POLICY.md) 與 [PLANET_PERFORMANCE_SCENARIOS.json](PLANET_PERFORMANCE_SCENARIOS.json)：基準86.4h/年、假想成本53.9/15.9/30.2%、25%額外開銷、五組假想120.77/47.34/31.71/12.08/6.69分鐘/年；快速5–15分鐘、高擬真30–120分鐘、研究不限時，全部 NOT_BENCHMARKED。保留自主權威、相機獨立、守恆、原驗收、60/30/10及暫緩回訪。M0R102 下一步、M0R101 WIP、M0R34 latest_verified 不變；未實作或放行。

2026-12-11 M0R102 同輸出帳本剖析完成。三種網格原始與 gzip 位元組、科學結果及 M101 封存相符，130/130 選定測試。新編碼器整輪冷啟動中位慢 0.61%、暖機快 0.90%，未採用。下一輪 M0R103 轉到微型世界既有紀錄的固定斷面水量／輸沙與峰值時間窗觀測。


2026-12-11 M0R103 恢復與並行驗證：原有單斷面分支 0966ffb 已存在但舊 handoff 未登記；原封存 892 checks 及7份新增公開 blob 核對吻合，保留為 canonical WIP。另一輪從同一 M0R102 父節點獨立完成18斷面/1116時間窗/151選定測試，保存為 wip/m0r-103-transect-crosscheck（7a56895）及獨立封存，8份公開 blob 核對吻合。兩分支原始斷面/方向/峰值定義不同，不合併、不互相疊加 ZIP；詳見 LATEST.json work_in_progress.parallel_crosscheck。下一輪以 canonical M103 接續 M0R104 固定深度閾值濕地/淹水範圍觀測；可引用補驗但不重複開發。所有原始門檻及效能目標未改，M0R34 latest_verified 不變。


2026-12-11 使用者認可 631 清楚路線圖，見 [ROADMAP_631.md](ROADMAP_631.md)。下一批十個候選工作包（6物理/3地圖/1工具）按依賴及新證據調整，非工時或硬性編號；M0R104仍為下一步，原門檻、效能章程及M0R34/M0R103指標不變。


2026-12-11 M0R104 固定陸地遮罩/水深閾值觀測已完成有界診斷：15快照、60組門檻、100隨機、30/30選定測試，兩次重演一致，海陸事件依版本分開。整數位元遮罩與有理數/集合參考完全一致，準備資料局部配對耗時降低92.78%，僅採用於唯讀診斷，非整體速度。遠端9新增公開檔案/1628清單、封存903檔/902校驗及讀回。下一輪 M0R105 候選災害觀測整合，按ROADMAP_631第2項；不宣稱實際洪水或普通雨/暴雨比較，M34正式核實與歷史阻斷不變。


2026-12-11 M0R105 水文觀測整合有界通過：15快照/14版本轉換/40子步/12流量時窗/2零時長海面事件；37/37選定測試，完整父結果重演及新結果逐位元一致。海面下降時原有7m²達1mm門檻的新增濕潤土地由海洋成員變為非海洋、存水仍在；非災害判定或真實退潮驗證。索引法輸出等價但2/5較快、耗時中位配對比1.021872，不採用，保留線性預設。9份公開新增檔讀回，封存913檔/912校驗及逐位元讀回。下一輪M0R106為631第3項時間窗峰值保留工具，之後轉物理集水區交換；所有原門檻及M34核實版本不變。


2026-12-11 M0R106 時間窗峰值保留工具有界通過：43/43選定測試、105版本範圍、455兩段組合、13檢查點恢復、100隨機組合；M105完整父重演及兩次新重演一致。保留40子步原生區間峰值及兩次零時長海面事件，無瞬時峰或連續暴露推定。平衡索引5/5較快，局部查詢中位配對比0.43967，採用於重複唯讀查詢，非整體效能。8公開新增檔讀回、1645清單、封存922檔921校驗逐位元讀回。下一輪 M0R107 回到631第4項集水區水量交換；原門檻不變。使用者長期淹水設施失效退役提議保存於 [ASSET_LIFECYCLE_RETIREMENT.md](ASSET_LIFECYCLE_RETIREMENT.md)，保留物質、殘骸、歷史及適用物理；候選NOT_RUN，不插隊。


2026-12-11 使用者明確確認「設施生命週期與失效退役機制」可以做，要求比照現實；詳見 ASSET_LIFECYCLE_RETIREMENT.md。由提議更新為已確認長期研究方向，不是已核准具體損傷參數或正式運行。M0R107 集水區交換及631原順序不變。


2026-12-11 M0R107 集水區有限水量交換有界通過：49/49選定測試、20步合成循環、200隨機、兩次重演相符，60kg全程守恆0ng。重用natural.runoff合成線性率，不是校準水力。單次索引掃描與逐庫參考同輸出，256庫512鏈5/5較快、中位配對比0.081215，僅候選交換採用。8公開檔讀回、1653清單、封存931檔930校驗逐位元讀回。下一輪M0R108為631第5項低成本河網；原門檻不變。設施退役已確認為現實驗收長期研究，NOT_RUN。


2026-12-11 M0R108 固定低成本河網候選有界通過：55/55選定測試、8解析案例480步/200隨機800步/匯流封閉湖盆20步、總1300步0ng殘差，兩次科學重演一致。線性儲水參數非真實旅行時間，最細誤差0.5824%/0.7295%，1ng量化停滯保留。256節點255連線20步快取拓撲4/5較快、中位配對比0.722299；首組顯著變慢原樣保留，僅隔離重複候選採用，不稱整體加速。8公開檔讀回、1661清單、封存940檔939校驗逐位元讀回。下一輪M0R109為631第6項W04/T04/T06新方法稽核，有新假設才補驗，否則轉第7項日照低階熱平衡。原門檻不變，設施退役確認但NOT_RUN。


2026-12-11 M0R109 第6項稽核完成，無具體新修復假設，保留W04/T04/T06等門檻及回訪條件，不重跑舊失敗。接續M0R110第7項理想球面每日平均日照/單層線性熱量候選有界通過：60/60選定測試、25日照/20熱量獨立比較/100隨機，全球等面積積分及能量帳本測試，兩次重演一致。固定日照快取4/5較快、中位配對比0.51155，首組反向波動保留；僅隔離驅動採用。9公開檔讀回、1670清單、封存950檔949校驗逐位元讀回。M109稽核與M110合併發布，無獨立M109封存。下一輪M0R111可變外部強迫與緯度帶積分補驗，仍屬第7項，若無獨立效益轉第8項。無實際氣候校準或正式AST/CLM准入，原門檻不變。


2026-12-11 M0R111 第7項可變指定日照/等面積緯度帶熱量補驗完成：65/65選定測試、6獨立幾何/6全球強迫積分、12天8帶96熱量回執，兩次科學重演逐位元一致。4鍵LRU只快取幾何，反照率每步重算，32帶48天5/5較快、中位配對比0.577439，48→23次帶積分，限定隔離候選採用。8公開檔讀回、1678清單、封存959檔958校驗逐位元讀回。第7項有界研究完成，非實際季節/氣候/AST/CLM驗收；下一輪M0R112轉第8項區域水氣/降雨前置，先稽核重用，有限水量與潛熱帳本。所有歷史門檻不變。


2026-12-11 M0R112 第8項水氣凝結前置候選有界通過：70/70選定測試、204案例（143凝結）、水量0ng、50位十進位同方程數值參考最多1ng差異、能量殘差9.31e-8J，兩次重演一致。固定氣壓、液態範圍、簡化熱容量與潛熱；瞬時平衡事件非降雨。Newton候選同輸出但0/5較快、中位配對比2.720957，不採用，保留二分搜尋。8公開檔讀回、1686清單、封存969檔968校驗逐位元讀回。下一輪M0R113有限區域水氣交換與雲水落地，仍屬第8項；不重複根求解優化。所有歷史門檻不變。


2026-12-11 M0R113 本地累積封存已完成並自使用者檔案庫逐位元讀回，見 LATEST.json local_checkpoint。200組、18明示步、818區域凝結調整、76/76選定測試，水殘差0ng；快取候選未採用。遠端程式尚未發布，M112 remote WIP 與 M34 latest_verified 不變。先恢復核對並發布 M113，再按 ROADMAP_631 第9項微型世界演化觀察；所有歷史阻斷、W08/E134及普通雨/暴雨 NOT_RUN 保留。


2026-12-11 M0R113 遠端 WIP 已發布並讀回，8份公開新增 blob 與本地封存相符，1694清單保留1686舊項。M34/M112/M113 三封存3123內部校驗重新通過，原始大結果留累積封存。下一步 M114 ROADMAP_631 item9 微型世界演化觀察，M34 正式核實不變，所有阻斷保留。


2026-12-11 M0R114 微型世界演化本地累積封存完成並逐位元讀回；自然15/文明11分離版本、226歷史比對、110/110選定測試；增量壓縮體積下降但讀取變慢，僅作儲存候選。先按 LATEST.json local_checkpoint 發布核對 M114，再轉 ROADMAP_631 item10 入滲/蒸發小型水循環。M113 remote WIP、M34 latest_verified 不變，所有原阻斷保留。


2026-12-11 M0R114 遠端 WIP 已發布讀回，9份新增公開 blob 與封存相符，1703清單保留1694舊項。M34/M113/M114 三封存3143內部校驗重新通過。26版自然/文明獨立演化，226回放對照；增量儲存較小但查詢較慢，不啟用。下一步 M115 ROADMAP_631 item10 入滲/蒸發及有限水循環前置研究。M34正式核實與所有阻斷不變。


2026-12-11 M0R115 本地累積封存已完成並自使用者檔案庫逐位元讀回，見 LATEST.json local_checkpoint。200組、2步封閉盆地、116/116選定測試，水與潛熱帳本殘差0。10kg降雨3kg蒸發陸水增7kg，僅水量部分夾具，W13/E139仍NOT_RUN。遠端原始碼尚未發布，M114 remote WIP 與 M34 latest_verified 不變；先核對發布M115，再研究非揮發溶質及有限輸運的獨立前置問題，無新證據則依631轉向。所有歷史阻斷與普通雨/暴雨NOT_RUN保留。


2026-12-11 M0R115 遠端 WIP 已發布讀回，8份公開 blob 與封存相符，1711清單保留1703舊項。M34/M114/M115三封存3164內部校驗通過；完整原始結果與完整選定測試紀錄保留於封存。下一步 M116 非揮發溶質與有限輸運，正式 W13/E139及所有阻斷不變。


2026-12-11 M0R116 本地累積封存完成並自使用者檔案庫逐位元讀回，見 LATEST.json local_checkpoint。200組、6明示步、7海陸遮罩獨立對照、122/122選定測試，水/潛熱/溶質殘差0。單一非揮發示蹤物、指定溶解容量、乾涸殘留；海陸為獨立診斷，非動態耦合。效能候選未達採用門檻。遠端程式尚未發布，M115 remote WIP、M34 latest_verified 不變。先恢復核對發布M116，再盤點631前十項與依賴，選擇新物理或轉向，不重複溶質調校。W13/E139及所有歷史阻斷保留。


2026-12-11 M0R116 遠端 WIP 已發布讀回，8份公開 blob 與封存相符，1719清單保留1711舊項。M34/M115/M116三封存3185內部校驗通過；完整結果、122項選定測試及初次stdout失敗紀錄保留封存並登記雜湊。第一批631十項有界研究/稽核告段落，非正式放行。下一步 M117 原W06/E132 含水層水頭驅動交換；不重複溶質調參。所有原門檻保留。


2026-12-11 M0R117 累積本地封存已保存並檔案庫逐位元讀回，見 LATEST.json local_checkpoint。W06有限雙含水層200組/70動態步/128選定測試，水殘差0，三時間步解析對照單調收斂，100+10-30kg部分夾具通過；整數候選未達採用門檻。遠端仍M116，M34正式核實不變。先發布核對M117，再評估獨立土壤入滲物理或小水循環相依，無新證據則轉向。所有原門檻保留。


2026-12-11 使用者再次明確確認：水循環前置研究告一段落後，重新盤點下一批 631 工程路線，不在同一問題上無限鑽研。先核對本批已驗證成果、未解阻斷及依賴，僅有新物理假設、獨立證據或可量測工程效益才繼續同題研究；否則保留失敗、適用域與回訪條件，轉向下一批可獨立開發的物理、地圖、工具工作。長期60/30/10為資源指引，非硬性輪次；不降低原始驗收門檻、不刪除預定自然現象、不提前啟用runtime。當前 M117 本地檢查點的恢復與發布順序仍依 LATEST.json 頂層 next，這項確認不代表任何研究已正式放行。 詳見 ROADMAP_631.md。


2026-12-11 M117 遠端 WIP 已發布，8份新增公開 blob 與封存相符，1727清單保留1719舊項；M34/M116/M117三封存3206內部校驗通過。下一步 M118 Green-Ampt 有界積水入滲候選；原 W06/W13 與其他阻斷保留。


2026-12-11 M118 本地累積封存已保存，1029內部校驗及檔案庫逐位元讀回通過；200組、134/134選定回歸，水殘差0，10秒拆分差3ng；縮限搜尋優化未採用。遠端WIP仍M117。先發布核對M118，然後暫停孤立水循環研究，依使用者確認重新盤點下一批631工作與整合相依，無新證據不再同題鑽研。M34正式核實及原門檻不變。


2026-12-11 M117、M118遠端發布均已核實；M118八份公開blob讀回與封存相符，1735清單保留1727舊項。M34/M117/M118三封存3226內部校驗通過。重新跑M118六項新增測試與200組科學輸出，SHA與原件完全相符；134項為原選定回歸紀錄，本次未全部重跑。依使用者要求，停止孤立水循環前置研究，先盤點下一批631，見 ROADMAP_631_BATCH2_PROPOSAL.md；草案尚非具體順序核准。正式M34與原門檻不變。


2026-12-11 使用者要求依第二批候選順序繼續，M119 W26跨owner離線契約候選本地封存完成，1039校驗及檔案庫逐位元讀回通過。200組/2400轉移/600獨立帳本、140/140選定回歸，索引候選採用（僅局部）。不等於W26正式驗收或水循環整合。遠端仍M118，M34正式核實不變。先核對發布M119再轉第二批第2項W22暴露時間觀測，所有阻斷保留。


2026-12-11 M119遠端WIP已發布，8份新增blob與封存相符，1743校驗清單保留1735舊項。M34/M118/M119共3246內部校驗通過；140項為先前選定測試，本輪發布未重跑。下一步第二批第2項M120 W22暴露時間診斷；無實際災損或正式准入。


2026-12-11 M120 W22暴露時間候選本地累積封存完成，1050檔/1049內部校驗及檔案庫逐位元讀回通過。200組獨立逐ns對照，146/146選定回歸；15歷史點、100格3秒無全區間水深證明，未知時間不視乾燥。索引候選採用僅局部。遠端仍M119，M34正式核實不變。先核對發布M120，再轉第二批第3項W12冰水相變。所有原門檻保留。


2026-12-11 M120遠端WIP已發布，8份新增blob與封存相符，1751校驗清單保留1743舊項。M34/M119/M120共3266內部校驗通過；146項為先前選定測試，本輪發布未重跑。下一步第二批第3項M121 W12冰水相變；不推論真實冰川/海平面或正式准入。


2026-12-11 M121 W12純水冰水相變候選本地累積封存完成，1060檔/1059內部校驗及檔案庫逐位元讀回通過。200組+4明示步，152/152選定回歸，水及相變潛熱殘差0。理想等密度固定水面陸冰融水入海與浮冰融化區別通過；gcd優化未達門檻。遠端仍M120，M34正式核實不變。先核對發布M121，再轉第二批第4項W16元素與化學交換，無證據不捏造反應常數。正式W12/E138及其他門檻保留。


2026-12-11 M121遠端WIP已發布，8份新增blob與封存相符，1759校驗清單保留1751舊項。M34/M120/M121共3286內部校驗通過；152項為先前選定測試，本輪發布未重跑。下一步第二批第4項M122 W16元素與化學交換；不捏造動力學或正式准入。


2026-12-11 M122 W16元素計量候選本地累積封存完成，1071檔/1070內部校驗及檔案庫逐位元讀回通過。200組4000事件及3明示批次，158/158選定回歸，七元素/能量殘差0；初次測試生成器錯誤保留，稀疏候選未達採用門檻。遠端仍M121，M34正式核實不變。先核對發布M122，再轉第二批第5項W27/OPT代表性負載效能剖析；非真實反應速率或正式W16准入。所有原門檻保留。


2026-12-11 M122遠端WIP已發布，8份新增blob與封存相符，1767校驗清單保留1759舊項。M34/M121共2237內部校驗重新通過，M122封存1070內部校驗通過，6項新增測試再次實跑及科學輸出SHA一致；158項為已保存的選定測試，不是本次重跑全部。初次失敗、完整原始結果與選定回歸紀錄留封存並登記SHA。下一步第二批第5項M123 W27/OPT代表性工作負載剖析，保留原門檻。


2026-12-11 M0R123 代表性工作負載效能本地檢查點已保存且逐位元讀回：3類獨立工作負載、30冷暖配對/60計時/6堆記憶體樣本、164/164選定測試，完整原始資料等價；gzip level3 存檔增加14.63–23.76%，超過預登記2%上限，不採用。先按 LATEST.json local_checkpoint 恢復發布並讀回，再轉第二批631第6項W05/W15風化及土壤存量。M122遠端WIP與M34正式核實不變；原驗收全保留。


M0R123 公開發布讀回完成，七份新增檔案與封存 Git blob 相符，1774 清單保留1767舊項。下一步 M0R124 W05/W15 風化與土壤存量；gzip level3 不採用，不再重複調參。M34正式核實不變，所有原門檻保留。


M0R124 風化與土壤存量本地檢查點已核實封存與讀回：200組6000轉移、五步明示、五元素及乾質量殘差0、170/170選定測試。固定合成物質包、非實際化學風化或土壤養分模型，無權威更新。索引收益未達預設門檻，不採用新優化。先按 LATEST.json local_checkpoint 恢復發布，再第7項多尺度地表/地下唯讀視圖。M123遠端WIP、M34正式核實及所有原門檻保留。


M0R124 公開發布讀回完成，八份新增檔案與封存 Git blob 相符，1782 清單保留1774舊項。下一步 M0R125 多尺度地表與地下唯讀視圖；不重複孤立風化研究，M34正式核實及原門檻保留。


M0R125 多尺度地表/地下唯讀研究已恢復、重驗並核實本地封存：26歷史幀/78投影、200獨立合成案例、180/180選定測試；歷史地下資料全未知，獨立合成證據不得接到歷史權威。索引分組通過局部效能門檻，僅候選顯示採用。先按 LATEST.json local_checkpoint 恢復發布，再第8項W17/E143生態有限資源與生物量。M124遠端WIP、M34正式核實與所有原門檻保留。


M0R125 公開發布讀回完成：M34/M124/M125 外層及3395內部校驗通過，12份新增公開blob與恢復封存相符，1794清單保留1782舊項；原180選定測試保留，本輪發布未重跑。下一步 M0R126 W17/E143 生態有限資源與生物量，先稽核ECO09及既有候選，依分段執行章程接續。M34正式核實及所有原門檻保留。


M0R126 生態有限資源與生物量候選本地檢查點已核實封存：200合成案例、980棲地紀錄、2940遷移列、四明示步，碳氮其他乾物質與水量殘差0；本輪8新+44相關依賴=52選定測試，先前M125的180未重跑或計入。索引同輸出局部門檻通過。合成固定物質包非真實生態或化學反應。1131檔/1130內部校驗及檔案庫逐位元讀回通過。先依 LATEST.json 發布核對，再第9項W22/W23設施生命週期唯讀狀態。M125遠端WIP、M34正式核實及全部原門檻保留。


M0R126 公開發布讀回完成：M34/M125/M126 外層及3427內部校驗通過，8份新增公開blob與封存相符，1802清單保留1794舊項；前次52選定測試保留，本輪發布未重跑。下一步 M0R127 W22/W23 設施生命週期唯讀狀態，先稽核退役章程、暴露支持及既有資產契約，不推論災損、不啟用刪除或物質轉換。M34正式核實及原門檻保留。


M0R127 設施生命週期唯讀候選本地核實封存：200合成案例、1337資產紀錄、6373保留觀測、11歷史文明幀（狀態未知），10新+39相關依賴=49選定測試。參照FEMA/FHWA/FAO/Manitoba/EPA現實指引，僅定性約束，不移植損傷或退役門檻。功能、實體、阻塞、材料及歷史分開；不自動刪除或轉移物質。索引同輸出局部門檻通過，1141檔/1140內部校驗及檔案庫逐位元讀回通過。先依LATEST.json發布，再第10項W14海岸河流與地形反饋再稽核。M126遠端WIP/M34正式核實及所有原門檻保留。


M0R127 公開發布讀回完成：M34/M126/M127 外層及3448內部校驗通過，8份新增公開blob與封存相符，1810清單保留1802舊項；前次49選定測試保留，本輪發布未重跑。摘要抄錄雜湊不符曾被攔截，修正並與原封存相符後才提交。下一步 M0R128 第10項W14海岸河流與地形反饋再稽核；只有新方法或獨立基準才實驗，否則保留阻斷並盤點下一批。M34正式核實及全部原門檻保留。


M0R128 第十項W14再稽核本地封存已核實：重用W02/W04靜水重構於T01/T03混合固定河床，原M97兩個負對照在新候選同網格/.01s條件均零水深與流量漂移，14靜水+4擾動案例/99步、7新+31相關依賴=38選定測試，兩次科學重演一致。固定河床而非移動地形，T04/M81 FAIL、W04 OPEN、T06動態反饋BLOCKED、E140 NOT_RUN與所有原門檻保留。幾何快取同輸出局部效益通過，1152檔/1151內校驗及檔案庫逐位元讀回通過。先依LATEST.json發布，再盤點第二批並提出第三批631候選順序，無新證據不反覆調固定床。M127遠端WIP/M34正式核實不變。


M0R128 公開發布讀回完成：M34/M127/M128 外層及3469內部校驗通過，8份新增公開blob與封存相符，1818清單保留1810舊項；前次38選定測試保留，本輪發布未重跑。第二批10項有界候選研究均已發布；下一步盤點依賴、阻斷與證據，提出第三批631候選順序供使用者審閱。固定河床成果非移動地形放行；M34正式核實及所有原門檻保留。


第二批631十項有界研究已發布並完成階段盤點；第三批候選見 [ROADMAP_631_BATCH3_PROPOSAL.md](ROADMAP_631_BATCH3_PROPOSAL.md)，待使用者審閱。建議先W09大氣化學，再W10海洋分層熱鹽，兼顧大氣垂直結構、重力、內部熱傳、礦床與分層/空間/觀測視圖、證據索引。此為規劃非新物理實跑，所有原始准入保留，依LATEST.json頂層next接續。


M0R129 W09/E135 合成臭氧有限庫存候選已本地核實封存：200組2100事件，氧原子/能量殘差0，6新+6依賴選定測試；排序捷徑未採用。1161檔/1160內校驗及檔案庫逐位元讀回一致。未發布程式，不代表實際臭氧層或正式准入。先依LATEST.json發布再進W10；M34/M128及全部原門檻不變。


M0R129 公開發布讀回完成：M34/M128/M129 外層及3489內部校驗通過；8份新增公開blob與封存相符，1826清單保留1818舊項。原12選定測試未重跑，完整科學原始資料留於封存。下一步M130 W10/E136兩層海洋水鹽熱有限交換。M34正式核實及所有原門檻保留。


M0R130 W10/E136 兩層海洋水鹽熱帳本本地封存已核實：200組600輸運包，水鹽熱殘差0；6新+24依賴共30項選定測試，優化前後一致；整數比例計算同輸出局部效益達門檻。1171檔/1170校驗及檔案庫逐位元讀回一致。未發布公開程式，不代表真實海洋環流、密度或溫度。先依LATEST.json發布，再第三批第3項垂直唯讀視圖；M34/M129及所有原門檻保留。


M0R130 公開發布讀回完成：8份新增公開blob與封存相符，1834清單保留1826舊項；首次測試blob抄錄不符已在提交前校正。完整科學原始資料及優化前日誌留於封存。M130共30項選定測試（前後相同身份不重複計）；不代表W10正式准入。下一步M131大氣海洋垂直唯讀視圖。M34正式核實及原門檻保留。


M0R131 大氣海洋邏輯分層唯讀視圖本地封存核實：400獨立合成案例與26歷史快照分離，426視圖、1052邏輯層、3000已知欄位含202零、208未知。33選定測試優化前後通過，索引同輸出局部門檻通過。1181檔/1180校驗，檔案庫逐位元讀回一致。未發布公開程式；沒有實際垂直幾何、溫壓密度或環流。先依LATEST.json發布，再W08/E134等溫靜力剖面；M34/M130及原門檻保留。


M0R131 公開發布讀回完成：8份新增公開blob與封存相符，1842清單保留1834舊項；完整科學原始資料及優化前日誌留於封存。33項選定測試不重複計，無實際垂直幾何或物理准入。下一步M132 W08/E134固定重力等溫理想氣體靜力剖面。M34正式核實與原門檻保留。


M0R132 等溫乾理想氣體靜力剖面本地封存核實：202柱/2407區間，60位Decimal解析參考最大相對誤差5.006e-15、壓力重量殘差1.863e-9 Pa，31選定測試優化前後通過，係數快取達門檻。1191檔/1190校驗，檔案庫逐位元讀回。未發布程式，非真實天氣或W08正式准入。先依LATEST.json發布，再W01/E127重力潮汐差分稽核。M34/M131與原門檻保留。


M0R132 公開發布讀回完成：8份新增公開blob與封存相符，1850清單保留1842舊項；完整科學原始資料及優化前日誌留於封存。31項選定測試不重複計，非真實大氣或W08正式准入。下一步M133 W01/E127行星重力與潮汐差分稽核。M34正式核實與原門檻保留。


M0R133 本地封存核實，201組/4804差分、30選定測試、係數快取通過，1201檔/1200校驗，檔案庫讀回一致。尚未公開程式。依LATEST.json發布，再W03/E129。原門檻保留。


M0R133 公開發布讀回完成：8份新增公開blob與封存相符，1858清單保留1850舊項；完整科學原始資料及優化前日誌留於封存。30項選定測試不重複計，非實際天體曆、海潮或W01正式准入。下一步M134 W03/E129行星內部熱傳導稽核。M34正式核實與原門檻保留。


M0R134 本地封存核實，12組1236步、26選定測試、球殼熱傳解析收斂與能量對帳通過、快取採用，1211檔/1210校驗，檔案庫讀回一致。尚未公開程式。依LATEST.json發布，再M135球面局部空間支撐。原門檻保留。


M0R134 公開發布讀回完成：8份新增公開blob與封存相符，1866清單保留1858舊項；完整原始資料及優化前日誌留於封存。26項選定測試不重複計，非實際地球內部或W03正式准入。下一步M135球面與局部空間支撐稽核。M34正式核實與原門檻保留。


M0R135 本地封存核實，105組17478相交列、35選定測試、球面矩形面積和有限庫存對帳通過、局部索引採用，1221檔/1220校驗，檔案庫讀回一致。尚未公開程式。依LATEST.json發布，再M136 W07/E133。原門檻保留。


M0R135 公開發布讀回完成：8份新增公開blob與封存相符，1874清單保留1866舊項；完整原始資料及優化前日誌留於封存。35項選定測試不重複計；僅名義球面矩形面積與均勻庫存唯讀診斷，非任意地形或物理重映射。下一步M136 W07/E133有限礦床庫存稽核。M34正式核實及全部原門檻保留。


M0R136 本地封存核實，204組2405請求，元素與質量殘差0，35選定測試，整數優化採用，1233檔/1232校驗，檔案庫讀回一致。尚未公開程式。依LATEST.json發布，再M137 W28/E154。原門檻保留。


M0R136 公開發布讀回完成：8份新增公開blob與封存相符，1882清單保留1874舊項；原始科學資料、初次匯入失敗、初步效能與優化前日誌留於封存。35項選定測試不重複計，非實際礦床或W07正式准入。下一步M137 W28/E154觀測、不確定性及缺測視圖。M34正式核實及原門檻保留。


M0R137 本地封存核實，201組4804列、36選定測試、缺測分離與校準留出誤差報告精確參考通過、索引採用，1247檔/1246校驗，檔案庫讀回一致。尚未公開程式。依LATEST.json發布，再M138證據索引與恢復。原門檻保留。


M0R137 公開發布讀回完成：8份新增公開blob與封存相符，1890清單保留1882舊項；原始科學資料、失敗及啟動警告、優化前日誌留於封存。36項選定測試不重複計；非實際DEM、權威同化或W28正式准入。下一步M138證據索引與恢復流程，之後盤點第三批。M34正式核實與全部原門檻保留。


M0R138 本地累積封存已核實並讀回：86筆 M129–137 證據、344次查詢與掃描一致、29項選定測試通過；重複唯讀查詢採索引，單次含建置成本保留掃描。1256檔/1255校驗。尚未公開程式，先依 LATEST.json 恢復及發布，再盤點第三批與提出第四批。M34正式核實、M137遠端WIP及全部原門檻不變。LATEST.json僅改為緊湊JSON格式以降低上下文成本，歷史欄位保留。


M0R138 公開發布讀回完成：8份新增公開 blob 與封存相符，1898清單保留1890舊項；完整原始查詢資料留於檔案庫封存，29項選定測試不重複計。第三批十項有界研究均已發布，非正式准入。第四批候選見 [ROADMAP_631_BATCH4_PROPOSAL.md](ROADMAP_631_BATCH4_PROPOSAL.md)，先供使用者審閱，再依 LATEST.json 頂層 next 執行；M34正式核實及所有原門檻保留。


M0R139 已依使用者確認接續第四批第1項，輻射吸收/反射/透射有界候選發布讀回。204案例、29選定測試、固定光學係數重用優化；8新增公開檔案與封存相符，1906公開校驗項保留舊1898項。下一步第四批第2項 W11/E137 海洋溶解成分及有限交換，依 LATEST.json。M34正式核實及原門檻保留。


M0R140 海洋多溶解成分有限交換有界候選已發布讀回。201案例、30選定測試、五種存量精確守恆；合併迴圈優化採用。8新增公開檔案與封存相符，1914公開校驗項保留舊1906項。下一步第四批第3項大氣與海洋資料覆蓋及來源唯讀視圖，依 LATEST.json。M34正式核實及原門檻保留。


M0R141 大氣與海洋資料覆蓋及來源追蹤唯讀候選已發布讀回。405來源案例、7009欄位、454查詢、35選定測試，索引優化採用；8新增公開檔案與封存相符，1922公開校驗項保留舊1914項。下一步第四批第4項 W15/E141 土壤水與養分有限存量，依 LATEST.json。M34正式核實及原門檻保留。


M0R142 土壤氮磷有限存量交換候選已發布讀回。203案例、2842元素交換紀錄、44選定測試、氮磷與水量精確守恆；共用水量回執優化採用。8新增公開檔案與封存相符，1930公開校驗項保留舊1922項。下一步第四批第5項 W16/E142 跨圈層碳及元素有限存量，依 LATEST.json。M34正式核實與原門檻保留。


M0R143 跨圈層碳氮磷元素投影及有限交換候選已發布讀回。202案例、6005交換紀錄、36選定測試、三元素精確守恆，合併帳本優化採用。8新增公開檔案與封存相符，1938公開校驗項保留舊1930項。下一步第四批第6項行星 W04/E130 板塊 Euler 剛體旋轉，非水動力 W04，依 LATEST.json。M34正式核實與原門檻保留。


M0R144 行星板塊指定 Euler 剛體旋轉候選已發布讀回。203案例、2412球面標記、35選定測試、四元數獨立比對，共用旋轉係數優化採用。7新增公開檔案與封存相符，1945公開校驗項保留舊1938項。下一步第四批第7項地質、土壤及資源歷史疊層，依 LATEST.json。M34正式核實與原門檻保留。


M0R145 地質、土壤及資源歷史唯讀疊層已發布讀回。226案例、5976資料列、25選定測試，索引優化採用。6新增公開檔案與封存相符，1951公開校驗項保留舊1945項。下一步第四批第8項 W21/E147 有限燃料、水與燃燒能量前置，依 LATEST.json。M34正式核實與原門檻保留。


2026-12-12 使用者授權依工程成果調整631；依 [ALLOCATION_523_PHASE_POLICY.md](ALLOCATION_523_PHASE_POLICY.md) 第四批原順序收尾，第五批試行523（物理50／地圖20／整合工具及效能30），批末重新評估。當前 M145 WIP、M34核實基線及頂層 next M146 原樣保留；全部原門檻不變。歷史文檔的631指引按當時及本階段生效範圍理解。


2026-12-12 使用者確認長期浮動研究比例與重點，見 [ADAPTIVE_RESEARCH_ALLOCATION.md](ADAPTIVE_RESEARCH_ALLOCATION.md)。每批末或重大新證據於安全節點重新評估；631及523均為階段配置，非永久數字。第四批M146–148順序不變，第五批523暫定起點，依收尾證據調整。原始科學准入、歷史及所有工程限制保留。本項為政策更新，未新增物理測試。


M0R146 有限燃料、水分與能量的指定氧化前置已發布讀回。202案例、1604單元、34選定測試，固定元素帳本優化採用。7新增公開檔案與封存相符，1958公開校驗項保留舊1951項。下一步第四批第9項W22/E148複合事件時間線，依LATEST.json；浮動研究比例章程維持，第四批收尾後評估523。M34正式核實及全部原門檻保留。


M0R147 複合事件時間線唯讀候選已發布讀回。202案例、3687時間區段、26選定測試、六份歷史來源核對，掃掠優化採用。7新增公開檔案與封存相符，1965公開校驗項保留舊1958項。下一步第四批第10項W26/E152跨owner排程及回執稽核，依LATEST.json；之後盤點第四批並依浮動比例章程評估第五批523。M34正式核實及所有原門檻保留。


M0R148 跨owner排程及回執重送有界候選已發布讀回。100案例、300時間窗、3600交換、300重送、39選定測試，批量索引採用、單次保留掃描。7新增公開檔案與封存相符，1972公開校驗項保留舊1965項。第四批十項候選研究全部發布，非正式准入；下一步依 ADAPTIVE_RESEARCH_ALLOCATION.md 盤點第五批配置與順序，依 LATEST.json。M34正式核實與原門檻保留。


2026-12-12 第四批收尾依浮動章程完成盤點；第五批採523（5物理/2地圖/3工具整合候選），詳見 [ROADMAP_ADAPTIVE_BATCH5_523.md](ROADMAP_ADAPTIVE_BATCH5_523.md)。M34/M148 2539內部校驗及第四批十摘要96證據引用均吻合；本輪無新物理實跑。下一步第1項M149候選：實際字段語義、唯一存量與依賴圖適配，依LATEST.json。M34正式核實及M148 WIP、全部原門檻保留；第五批末或重大新證據重新評估比例。


M0R149 物理欄位語義、唯一存量及依賴圖有界候選已發布讀回。200隨機案例/3310工作節點、64四節點前向無環圖、33選定測試；12既有候選15實際欄位僅稽核未共同綁定。索引優化採用，8新增公開檔案與封存相符，1980公開校驗項保留舊1972項。第五批第1項完成，下一步第2項M150候選 W02/W08 輻射吸收至熱量接口，依LATEST.json。M34正式核實及所有原門檻保留，523仍為階段指引。


M0R150 輻射與地表熱量接口有界候選已發布讀回。203案例、803時間窗、22選定測試；浮點能量殘差在預登記容差內，固定光學係數重用優化採用。7新增公開檔案與封存相符，1987公開校驗項保留舊1980項。第五批第2項完成，下一步第3項M151候選 W08/W13 水氣、降雨及蒸發接口，依LATEST.json。M34正式核實、原門檻及浮動比例章程保留。


M0R151 水氣、降水、蒸發有界接口已發布讀回。207案例、72凝結案例、27選定測試；水及溶質精確守恆，能量殘差在容差內，整數優化未達採用門檻。7新增公開檔案與封存相符，1994公開校驗項保留舊1987項。第五批第3項完成，下一步第4項M152候選自然交換持久化及實際程序故障測試，依LATEST.json。M150熱量基準仍未綁定，M34正式核實、浮動比例章程及所有原門檻保留。


M0R152 自然交換單機持久化候選已發布讀回。4案例、12時間窗、144交換、8實際程序退出、12重送、16損壞拒絕、18選定測試；可信已核實資料庫舊回執索引優化採用。7新增公開檔案與封存相符，2001公開校驗項保留舊1994項。第五批第4項完成，下一步第5項M153候選土壤與地下水存量接口，依LATEST.json。M34正式核實、浮動比例章程與所有原門檻保留。


M0R153 土壤入滲與地下水存量有界接口已發布讀回。207時間窗、105積水案例、27選定測試，水量精確守恆；整數Darcy優化未達門檻不採用。7新增公開檔案與封存相符，2008公開校驗項保留舊2001項。第五批第5項完成，下一步第6項M154候選共同微型世界唯讀狀態，依LATEST.json；M150/M151熱量及M151/M153水量共同狀態未綁定。M34正式核實、浮動比例章程及所有原門檻保留。


2026-12-12 M0R154-A 原生唯讀快照小節點已保存於檔案庫並逐位元讀回，非完整 M154 遠端 WIP。47/47選定測試、1217窗（1216有效、1隔離）、6906欄位、200缺失查詢。M153 第205筆歷史輸入可變別名缺陷已重演核對，207物理結果不變、保留原證據。依 LATEST.json local_checkpoint 恢復 M34+M154A 累積包，完成 M154-B 實際地圖支撐與來源適配後才發布完整 M154。M34正式核實、M153遠端WIP及所有原門檻不變。


M0R154 A/B 唯讀地圖工作包已發布並讀回：51選定測試、26歷史快照、78投影、312視窗、52 SVG光柵化及2756像素核對。16新增公開檔案與封存相符，2024校驗項保留舊2008項。M125為M114原存量的唯讀別名；M135/M141/M154A仍分離，零物理綁定；靜態2D非實際共同世界。第五批第6項完成，下一步第7項 M155 W10/W11/W13 有限河口交換，依LATEST.json；M34正式核實、浮動比例及全部原門檻保留。


M0R155 河口與海洋有限交換候選已發布並讀回：205案例、203非零輸出、47選定測試，水/鹽/理想熱示蹤及五項溶解成分精確守恆。M108上一窗末端水量唯一別名、明示SEA_OUTLET及合成熱/物種基準；上游成分未綁定。不可變前窗快照重用優化採用，僅重複假設性查詢。7新增公開檔案與封存相符，2031公開校驗項保留舊2024項。第五批第7項完成，下一步第8項 M156 W15/W16/W17 養分限制生物量接口，依LATEST.json；M34正式核實、浮動比例及原門檻保留。


M0R156 有限養分生物量候選已發布並讀回：206案例、132非零增長、56選定測試，C/N/P/水/其他乾物質精確守恆；固定名義組成、唯一植物庫、前窗可用存量與明示競爭優先序，非真實生態反應。首次隨機超額供體拒絕保留並補專門負向測試；效能候選未達門檻，不採用。7新增公開檔案與封存相符，2038公開校驗項保留舊2031項。第五批第8項完成，下一步第9項 M157 共同世界時間及因果回執診斷，依LATEST.json；M34正式核實、浮動比例及原門檻保留。


M0R157 來源隔離時間線與提交回執唯讀候選已發布並讀回：3230紀錄、1134來源序列、63選定測試、8實際程序退出、12提交與8提交依賴、78歷史SVG視窗。保留100缺測與同一舊缺陷的2隔離投影，不建構共同物理時鐘或因果。來源分組批量索引採用；7新增公開檔案與封存相符，2045公開校驗項保留舊2038項。第五批第9項完成，下一步第10項 M158 代表性多模組效能量測、同工作同輸出比較與可證實瓶頸優化，然後依實證評估第六批浮動比例，依LATEST.json。M34正式核實與原門檻保留。


M0R158 代表性多模組工作負載候選已發布並讀回：47選定測試，冷暖各5對同輸出量測，20次完整輸出雜湊相同，批量唯讀時間線索引採用；冷/暖配對中位比例 .620846/.340470，非全球或共同物理效能。8新增公開檔案與封存相符，2053公開校驗項保留舊2045項。第五批10/10有界候選全部發布，正式准入不變。依浮動章程第六批試行613，詳見 [ROADMAP_ADAPTIVE_BATCH6_613.md](ROADMAP_ADAPTIVE_BATCH6_613.md)，下一步M159最小實際共同合成域綁定，依LATEST.json；M34正式核實與原門檻保留。


M0R159 新建明示共同合成域唯讀候選已發布並讀回：201案例、603原生獨立假設性運算、37選定測試、7唯一自由水庫及12原生唯讀別名。無共同物理步進；歷史來源、A/B與通用地下水、通用示蹤物與N/P、熱量仍不綁定。索引優化未達門檻不採用。7新增公開檔案與封存相符，2060公開校驗項保留舊2053項。第六批第1項完成，下一步第2項 M160 M151/M153 分階段有限水量耦合，依LATEST.json，明示時間、供體、熱/示蹤物限制；M34正式核實與原門檻保留。


M0R160 共同自由水量分階段耦合候選已發布並讀回：211案例、422原生階段、208非零入滲、66選定測試、精確水量守恆。M151→M153兩不重疊時窗，零溶質與非零入滲時零超額地表顯熱限制，無共同熱量或地下水輸運。降雨時間細分差250000 ng保留供M165回訪，效能候選未達門檻不採用。7新增公開檔案與封存相符，2067公開校驗項保留舊2060項。第六批第2項完成，下一步第3項 M161 M150/M151 能量基準稽核與有限相容耦合，依LATEST.json；M34正式核實與原門檻保留。


M0R161 地表熱量與水氣有界候選已發布並讀回：205案例、202非零潛熱轉移、61選定測試，七自由水庫精確守恆、Decimal解析參考最大熱量誤差2.772e-7 J、開放能量殘差2.773e-7 J。僅明示1m²有效熱庫、兩不重疊1s原生階段、T0指定供體及單次潛熱扣帳；不代表真實地表溫度或入滲熱輸運。效能候選未達門檻不採用。7新增公開檔案與封存相符，2074校驗項保留2067舊項。第六批第3項完成，下一步第4項M162實際地表逕流與河流、河口有限接口稽核，依LATEST.json；M34正式核實及全部原門檻保留。LATEST.json改緊湊JSON保留全部歷史欄位，降低上下文成本。


M0R162 地表逕流、河道及河口有限淡水候選已發布並讀回：207案例、201入滲、206非零逕流、164非零海洋輸出、41封閉出口；60選定測試，8帳本殘差精確0。五明示不重疊階段、指定有限交換量、兩節點合成河道；非真實逕流率、地形排水或海岸動力學。非零熱/溶質河流輸運不在範圍。效能候選未達門檻不採用。7新增公開檔案與封存相符，2081校驗項保留2074舊項。第六批第4項完成，下一步第5項M163地下水與河道有限交換相容性稽核，依LATEST.json；M34正式核實及全部原門檻保留。


M0R163 地下水與河道雙向有限交換候選已發布並讀回：207案例、153正向、153反向、101混合方向、41封閉河口；50選定測試、8帳本殘差精確0、三次重演逐位元一致。A/B分別與入口明示接觸，獨立容量及共同供體限制，六不重疊階段；非實際水頭/Darcy或基流模型，零成分基準僅合成宣告。第六階段索引優化中位耗時比例.931028，4/5較快，達門檻採用。7新增公開檔案與封存相符，2088校驗項保留2081舊項。第六批第5項完成，下一步第6項M164土壤水、養分與生物量相容性稽核，依LATEST.json；M34正式核實及全部原門檻保留。


M0R164 土壤水、氮磷及生物量分階段候選已發布並讀回：206案例、165生長及入滲事件明示終止、204非零LAND N/P阻止重新進入M160；五項共同存量殘差精確0，兩次最終輸出一致。先前43選定測試通過；新增非零河道/河口/地下水案例後全選定重跑逾時，最終7新增測試通過，保留中斷日誌。M163六階段後接M156/M142兩階段，非完整循環或真實生態，植物水與自由水分離。效能中位比例1.011197，2/5較快，不採用。7新增公開檔案與封存相符，2095校驗項保留2088舊項。第六批第6項完成有界研究發布，下一步第7項M165時間細分及獨立參考，依LATEST.json；M34正式核實及全部原門檻保留。


M0R165 時間細分及獨立離散參考已發布並讀回：63案例、1143原生雙階段、19選定測試、七水庫殘差0、兩次科學輸出一致。六組大雲水細分對假設性一階指數參考誤差下降，保留原1000000/750000 ng降雨差與1ng細分停滯；不是實際降雨或整體耦合收斂。M161–164實際時鐘稽核確認固定階段/指定總量及NP回流限制，無原生求解器變更。參考整數除法優化比例.619428，5/5較快，僅診斷採用。7新增公開檔案與封存相符，2102校驗保留2095舊項。第六批第7項完成有界研究發布，下一步第8項M166物理回執與持久交易，依LATEST.json；M34正式核實及全部原門檻保留。


M0R166 實際物理回執及持久交易候選已發布並讀回：4案例、8提交、56原生階段、16實際子程序退出、16重送核對、16命令拒絕、16邏輯損壞拒絕，恢復與不中斷邏輯帳本一致。9選定測試優化前後通過、兩次科學輸出一致。水/元素存量不變；生物量階段明示終止，非完整循環。索引重送查詢中位比例.909215，4/5較快，局部採用。7新增公開檔案與封存相符，2109校驗保留2102舊項。第六批第8項完成有界研究發布，下一步第9項M167已提交共同物理域唯讀地圖與時間線，依LATEST.json；M34正式核實及全部原門檻保留。


M0R167 共同物理域已提交狀態唯讀拓撲及時間線候選已發布並讀回：4世界、12已提交快照、56原生區間回執、144水庫觀測、60視窗/SVG序列、4缺失查詢、24拒絕，4來源資料庫邏輯及位元內容不變。19選定測試優化前後通過、三次輸出一致。無地理座標/地形；示意槽位非物理位置，區間非額外提交快照。捕獲歷史非即時。重複快照索引中位比例.924745、4/5較快採用。8新增公開檔案含實際SVG，2117校驗保留2109舊項。第六批第9項完成，下一步第10項M168共同候選工作量、歷史成本及浮動配置評估，依LATEST.json；M34正式核實及原門檻保留。


M0R168 共同候選工作量與歷史成本已發布並讀回：4獨立合成世界、19提交、122原生階段、23快照、128視窗、4來源不變、11選定測試及兩次科學重演一致。DB 108/120/196/284KiB，Python配置峰值約0.92–2.23MiB；非RSS、全球或長史預測。五對重新捕獲及暖捕獲批量/逐次查詢中位比例.657809/.037994，各5/5較快，僅同捕獲批量採用。9新增公開檔案，2126校驗保留2117舊項，補充封存1630內部校驗。第六批10/10有界候選發布完成，正式准入不變。依浮動章程第七批暫定523（50%物理、20%地圖、30%工具），[第七批研究路線](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/wip/m0r-168-workload/docs/ROADMAP_ADAPTIVE_BATCH7_523.md)，全部NOT_RUN；下一步M169含N/P土壤水相容性與有限輸運稽核，依LATEST.json。缺測是未知而非零；M34正式核實及原門檻保留。


M0R169 有界地表至土壤氮磷輸運候選已發布並讀回：205案例、203入滲、158非零氮、149非零磷、21選定測試、三次科學重演一致。M153實際入滲量接M142明示元素相分配，水/N/P精確守恆；M164實際釋放後土壤N7500/P5000 pmol，局部假設再入滲100ng，該控制地表養分輸運為零。非真實化學、地下水養分、持久重入或第二完整循環；原終止及零N/P防護不改。直接投影效能中位比例.877697、4/5較快採用。7新增公開檔案，2133校驗保留2126舊項，補充封存1645內部校驗。第七批第1項完成，下一步M170相容重入稽核，若不相容保留阻斷轉M171，依LATEST.json；M34及原門檻保留。


M0R170 安全重入稽核已發布並讀回，完整第二循環仍BLOCKED：6實際持久世界、12提交、84階段、16選定測試、兩次重演一致；6終止拒絕，3非零LAND N/P拒絕、3零N/P但入滲虧缺拒絕。植物取水7000ng與整數虧缺間距10000ng不相容，無精確新事件；不能取整抹水。3既有事件M169局部假設，僅1再入滲100ng，非權威循環。診斷整數效能比例.382862、5/5較快採用，僅診斷。7新增公開檔案，2140校驗保留2133舊項，補充封存1657校驗。第七批第2項診斷發布，下一步M171微量輸運餘數，保留新事件表示阻斷，依LATEST.json；M34及原門檻不變。


M0R171 有界降雨餘數候選已發布並讀回：112案例、3615邏輯步、530額外整數輸運步、111分段恢復、19選定測試、兩次重演一致，水量及餘數算術精確守恆。舊M160 1ng細分1/2/64得1/0/0；候選七種細分均1ng。M151原生回執不改，僅固定tau、T0、零蒸發/熱/溶質的局部候選；餘數非水庫、耗盡取消明示。整數提案中位比例.660872、5/5較快採用，非求解器加速。7新增公開檔案，2147校驗保留2140舊項，補充封存1669校驗，原v0.11 ZIP本輪單獨SHA匹配。第七批第3項完成，下一步M172明示合成幾何支撐，M170完整重入及事件表示阻斷保留，依LATEST.json；M34及原門檻不變。


M0R172 新建合成幾何支撐候選已發布並讀回：4新世界、8提交、56原生階段、12快照、60視窗、200解析幾何案例、40拒絕、15選定測試、兩次重演一致。100mm²陸地、100mm土層、局部非地理基準、河道/含水層錨點與原生拓撲；六未知支撐及接觸面積null，無舊世界回填、水頭或真實地形。視窗不改存量。批量驗證中位比例.076254、5/5較快，僅唯讀局部採用。8新增公開檔案，2155校驗保留2147舊項，補充封存1689校驗，原v0.11 ZIP單獨SHA匹配。第七批第4項完成，下一步M173有界水頭/接觸量綱稽核，錨點距離非水力路徑，依LATEST.json；M34及原門檻不變。


2026-12-12 M0R173 單一明示合成全濕接觸水頭診斷有界通過：104案例、25選定測試、零水量殘差、兩次重演一致；整數候選未採用。未實作多接觸、實地基流、持久權威或正式 runtime。下一步 M174 熱與溶質基準相容性稽核；M34 verified、原始阻斷與歷史保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-12 M0R174 明示合成河口非零理想熱與溶解成分輸運有界通過：108案例、540原生階段、35選定測試、24拒絕控制、八項存量零殘差、兩次重演一致；固定拓撲重用未達門檻不採用。M162零成分計算僅反事實參考，不重複入帳；不合併陸地熱基準或元素/物種，不啟用runtime。下一步 M175 可信本地歷史重演及檢查點成本，M34 verified及全部原始阻斷保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R175 可信本地全歷史重演低記憶體候選有界通過：四歷史109提交/662階段、12選定測試、8程序中斷、64損壞拒絕、32非法指令拒絕、24重送、三次原始輸出一致。逐筆回執比較完整保留所有重演與帳本核對；65提交Python追蹤峰值下降90.74%，配對中位耗時增加2.20%，僅明示選用，不改M166預設。兩次合併測試中斷保留，最終分批12通過。下一步 M176 已提交幾何/時間/光柵唯讀驗收；M34 verified及全部原始阻斷保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R176 已提交局部合成幾何光柵有界通過：4世界、8提交/56原生階段、12快照、72視窗、200隨機案例/8099像素、40拒絕、13選定測試；四原始輸出一致、四DB不變。分軸精確覆蓋中位耗時比 .176067，5/5較快，採用候選預設，保留原路徑；不代表真實DEM、渲染器或物理加速。下一步 M177 優先M164中斷選定回歸及正式閘證據稽核；M34 verified及所有原始阻斷保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R177 M164歷史選定回歸範圍已在M176累積源碼分七批補驗43/43，新增稽核工具4/4，47唯一選定測試通過；原中斷日誌保留，並非當年單批重跑或完整套件。四份正式登錄表與v0.11逐位元一致，331 E/13 PLAY NOT_RUN；原門檻/阻斷不變。下一步 M178 實際相容共同候選端到端成本、冷暖配對與下一批比例評估；M34 verified。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R178 第七批整合研究有界完成：4世界/33提交/206階段/37快照/48有效觀察、14選定測試、24拒絕、4DB不變、兩次最終輸出一致。新建/已有捕獲配對中位比 .997187/.811638，未同時達門檻，不採用；原路徑保留。第七批10包皆有研究結果，不等於正式放行；第八批暫維持523，先M179入滲事件赤字精確表徵，見 ROADMAP_ADAPTIVE_BATCH8_523.md（M178分支）。M34 verified、全部原門檻保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R179 入滲事件精確赤字表徵有界診斷通過：506組數值、6實際歷史、12選定測試、兩次原始輸出一致；整數等價算術中位比0.234628，僅局部採用。原M153/M118不支援有理數 forcing，完整重入仍BLOCKED；下一輪M180養分相態與上限來源。M34 verified，全部原門檻保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R180 養分來源宣告有界通過：201案例、18拒絕、21選定測試、兩次原始輸出一致；效能候選中位比1.00728，不採用。來源為外部釘選合成宣告，非實地或持久權威。完整重入仍BLOCKED，下一輪M181僅准入稽核，無相容證據轉M182。M34 verified及原門檻保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R181 第二循環准入稽核完成：6歷史、12提交、84階段、30拒絕、17選定測試、兩次輸出一致；完整重入仍BLOCKED。共用唯讀驗收資料中位比0.48831，僅測試流程採用。轉M182多域唯讀幾何；有獨立相容證據才回訪，M34 verified及原門檻保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R182 多域共同合成幾何唯讀有界通過：4域、8提交/56階段、54觀察、500獨立重疊控制、23拒絕、17選定測試、兩次輸出一致；批次核對中位比0.249723，僅候選觀察採用。無物理接觸、同步交易、真實地形；下一輪M183雨量餘數原生時窗相容性稽核。M181仍BLOCKED，M34 verified及原門檻保留。詳 LATEST.json、WORK_IN_PROGRESS.md。


2026-12-13 M0R183 雨量餘數原生時窗稽核完成：39組、278原生配對及278隔離雨窗、65補償、239時鐘缺口拒絕、691拒絕操作、16選定測試。1ng停滯隔離改善，大存量整步分步差異及土壤時窗阻斷保留；不整合。驗收局部複製中位比0.74368，採用。下一輪M184歷史阻斷回訪，缺新證據轉M185。M34 verified及原門檻保留。


2026-12-13 M0R184 歷史水力缺口回訪：M128固定非平床求解器原樣進行獨立局部斜坡解析對照，18組64步、24選定測試，6序列改善但混合網格28.71%/32.68%超過預設25%，4/6局部通過，保留新FAIL。字典索引僅新診斷採用，不宣稱歷史或引擎加速。下一輪M185完整重演效能。M34 verified及原門檻保留。


2026-12-13 M0R185 完整新捕獲效能：4實際歷史、109提交/662階段/113快照、80拒絕、14選定測試、兩次輸出一致。M167實際基準配對中位比0.761322，5/5較快，最大Python配置峰值比0.983556；採明示選用候選，不跳前綴、不改預設或宣稱全球加速。下一輪M186多域像素整合。M34 verified及原門檻保留。


2026-12-13 M0R186 多域精確光柵已發布並讀回：4實際合成世界、48四域/36子集視窗、929像素、12拒絕、17選定測試、兩次輸出一致。未知覆蓋保持未知，邊界裁切不代表接觸，庫存不重複。可分離軸計算配對中位比0.343069、5/5較快，僅候選採用。下一輪M187歷史回歸證據稽核。M34 verified及原門檻保留。


2026-12-13 M0R187 M74歷史重演缺口已分段補驗：封存及三獨立世界四段均成功，完整659371 bytes與歷史原始輸出逐位元一致，8選定稽核測試通過。原逾時保留，不是原單批重跑或全球排程驗證。下一輪M188整合配對成本及浮動配置審查；M34 verified及原門檻保留。


2026-12-13 M0R188 第八批整合研究完成：4域/8提交/56階段/12快照，24視窗6435像素，10拒絕、11選定測試、兩次原始輸出一致。新捕獲/已有捕獲五對中位比0.612590/0.400215、各5/5較快，單次Python配置峰值微增，採明示實驗組合候選，不改原生預設；基準含M186 naive，非全球或已優化生產路徑增量加速。第九批暫維持523（50%物理、20%地圖、30%工具），見 [ROADMAP_ADAPTIVE_BATCH9_523.md](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/8ae943cdf20b9bd83d2f186ddc9018c260793c08/docs/ROADMAP_ADAPTIVE_BATCH9_523.md)。下一步M189非均質球殼熱傳獨立參考，M34 verified及全部原門檻保留。


2026-12-13 M0R189 非均質球殼穩態熱傳有界通過：34合成組合/四細化/136案例/2720步/39020界面熱流核對，導熱對比1000:1，31選定測試，三份科學輸出一致。M134求解器不改，精確熱阻解析參考與界面溫度獨立核對，前綴熱阻工具配對中位比0.0260004，僅診斷採用。未驗異質瞬態收斂、地球材料、對流或正式E129。下一輪M190冰水顯熱/潛熱共同基準，M34 verified及原門檻保留。


2026-12-13 M0R190 純水顯熱/潛熱共同焓基準有界通過：207反演、80原生M121對照、138分數液態案例、79非零未使用熱量保留、8拒絕、11選定測試、兩份原始輸出一致。質量及能量算術精確守恆；整數約分診斷中位比0.607283、5/5較快，僅新診斷採用。原生相變不改，無鹽水、能量權威耦合或正式E138。下一輪M191球面剛性旋轉觀察，M34 verified及原門檻保留。


2026-12-13 M0R193 合併交付 M190 額外效能、M191–193。有界離線研究，75 項不重複選定測試通過。四域 18 個 64² 視窗對 M188 已優化路徑，完整捕獲暖機配對耗時比 .491–.570，既有捕獲 .212–.286。球面剛性旋轉 87 組，兩層海洋 884 步保留 153 步鹽差停滯。M193 測至 32 域，巢狀編碼峰值未過，改為平鋪後 64² 各規模局部可選，12² 保留原路徑。非全球速度，未改原生預設。LATEST.json 僅將遞迴歷史緊縮排版，舊內容完整。下一步 M194 以獨立時空或邊界證據回訪 M184，缺新證據轉 M195。M34 verified、正式門檻與歷史阻斷保留。


2026-12-13 M0R198 已發布，M189–198 第九批十項皆有有界結果。八域地圖與時間軸 9 個 64² 視窗，直接十對中位耗時比含完整重演 .57204、已有快照 .26242，兩組輸出逐位元相同，僅明示選用。M197 新增可接續分批回歸。236 個模組實跑嘗試，1780 項通過、M53/M57 兩項歷史失敗、M50 另六項缺 rasterio 未執行。M194 已定位混合網格初始空間不一致，M184 未修復。先核對 M34 與 M198 封存，再看 [第十批路線](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6456e2a3ed0dc2891f80bb8694fe0d574986da03/docs/ROADMAP_ADAPTIVE_BATCH10_523.md) 和 [回歸流程](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6456e2a3ed0dc2891f80bb8694fe0d574986da03/docs/m0r197_batches_review.md)。下一步 M199 仿射共用面重構前置，M34 verified 與所有原門檻保留。


2026-12-13 M0R203 已發佈第十批前五項，先核對 M34 與 M203。94 項去重選定測試通過。M199 全濕仿射前置通過，M200 六組最細相對誤差皆小於 3.5e−15，但三尺度嚴格遞減 0/6，保留失敗。M201 逐筆重演、M202 同位置重訪與 M203 鹽分餘數均為有界研究。鹽分停滯由 153 步減為 113 步，93 步變差，單位鹽反覆換邊。未改原生物理及預設行為。下一步按[第十批路線](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/12642a5ea17f20cafd7e0291e3496b7e3d83be88/docs/ROADMAP_ADAPTIVE_BATCH10_523.md)進行 M204 多密度顆粒比容與孔隙。M34 verified 和歷史阻斷全部保留。


2026-12-13 M0R204 多密度顆粒與孔隙診斷已發布並讀回：103合成組、1442存量端點、618幾何端點、14選定測試、兩次科學輸出一致。M124/M196不變，五固定合成密度、固體體積精確守恆，孔隙與高度僅三宣告幾何庫；其他未知，無孔隙水或地形回饋。共同分母診斷中位耗時比.82307245、5/5較快，僅明示選用。下一步M205選配地形依賴及可重現性，依LATEST.json；M34 verified及全部原始阻斷保留。


2026-12-13 M0R205 選配地形依賴補驗已發布並讀回：現有Rasterio1.5.0/GDAL3.12.1，原M50六項全通過，兩次科學結果與歷史逐位元相同；21選定測試含3新增、M197重用3回執、1162已安裝套件檔案指紋。雜湊候選兩工作量中位耗時比1.07009/1.07712、各0/5較快，不採用。未重跑全套、真實DEM仍BLOCKED_NETWORK、歷史M53/M57 FAIL及M197缺依賴紀錄保留。下一步M206球面曲邊及接縫反查，M34 verified及原門檻保留。


2026-12-13 M0R206 球面曲邊旋轉反查已發布並讀回：89組、8259查詢、28選定測試、兩次科學結果逐位元一致；緯度列索引400片段/800查詢中位耗時比.41397484、5/5較快、配置峰值相同，僅明示診斷選用。邊界及兩極容差帶非唯一權屬或面積；無形變、重映射或物理啟用。下一步M207異質瞬態熱傳獨立參考，若無新證據轉M208。M34 verified及原門檻保留。


2026-12-13 M0R207 異質瞬態熱傳已發布並讀回：六組封閉雙熱庫時間細化、三組雙材料球殼聯合細化及界面熱流皆通過，36運行/2019步、34選定測試、兩次科學輸出逐位元一致。最細溫度誤差0.0033133 K、界面相對誤差0.00040155。解析空間函數快取中位比.21487723、5/5較快、配置峰值相同，僅明示診斷選用。共同擴散率及界面節點限定，未驗任意材料、真實地球或E129，原生不變。下一步M208整合效能與第十一批配置審查，M34 verified及原門檻保留。


2026-12-13 M0R208 第十批整合效能審查已發布並讀回：四/八獨立域、8/16提交、56/112階段、9個64²視窗，8選定測試、兩次科學輸出一致。整輪M198 joined對standard配對比.846106/.892570；追加M201 wire對joined .997515/.980047未達增量門檻，不採用新組合准入，既有選配保留。世界建立及提交/檢查點/初次驗證成本占主要部分，不是純物理計時；全球年度目標仍未實測。第十批十項有界研究收尾，第十一批暫定514（物理50/地圖10/工具40），下一步M209分離交易與完整驗證成本。M34 verified、原門檻及歷史失敗保留。


## 2026-12-13 · 第十一批進度 M209–211，另整合 GEO08B

最新研究提交 [M211](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c1d33266cff15af24b053a0696e8f8384c9d502c/docs/m0r211_vortex_review.md) 已上傳並逐檔讀回。正式完整基線仍為 M0R-34-alpha1。按 LATEST.json 取得 M34 與 M211 累積補充包即可恢復。兩包分別有 1,178 與 2,322 筆內部校驗。另有七個歷史公開專屬檔案留在 Git。使用者的 [GEO08B 全球地形](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c1d33266cff15af24b053a0696e8f8384c9d502c/docs/geo08b_m208_review.md) 已整合，勿再套用舊 M170 補丁。只能讀取地形，未接入水流或淹水判定。

M204–208 科學輸出重算相同。M209 交易雜湊重用未達標。M210 已獨立檢查精確赤字與時窗，終止後再進入仍受阻。M211 旋轉流的六組 q 誤差均隨網格細化下降，水深只有兩組。完整回歸 1,866 通過、2 個原有失敗、0 跳過。保留 M53、M57、M184、M200 與全部原始門檻。下一步依 [原始批次計畫](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/c1d33266cff15af24b053a0696e8f8384c9d502c/docs/ROADMAP_ADAPTIVE_BATCH11_514.md) 做 M212，核對同一實際域的多提交成本與安全批次前置條件。保留所有重演與故障驗證。


2026-12-13 M0R212 批次交易前置已發布並讀回：四歷史61提交374階段，24實際程序中斷，96拒絕觀測，16選定測試；M175長歷史組合測試逾時保留，非全回歸。批次共同邊界等價但耐久可見性不同，不啟用正式批次；延後head寫入未達門檻，NOT_ADOPTED。依LATEST.json取得M34及M212累積補充包（1178及2337內部校驗）；下一步M213，保留原門檻與M34 verified。


2026-12-13 M0R213 反向交換有限供體診斷已發布並讀回：177歷史8688步45228窮舉、20選定測試、兩次科學重演一致。單粒鹽463→0換邊，但555步誤差惡化且停滯增加，明示數值需求取消，非物質消失，不啟用海洋。整數診斷中位比.58124、5/5較快，僅明示選用。依LATEST.json恢復M34及M213累積包（1178及2348內部校驗）；下一步M214，保留原門檻與M34 verified。


2026-12-13 M0R214 球面支撐版本診斷已發布並讀回：89案例8259獨立查詢、12四版歷史192查詢、32拒絕觀測、39選定測試、兩次科學重演一致。未知支撐/範圍外/未知庫存分離；同批相同宣告批次查詢中位比.17225424、5/5較快，僅明示選用。依呼叫端預期指紋，不宣稱全球即時性或物理權威。依LATEST.json恢復M34及M214累積包（1178及2364內部校驗）；下一步M215有獨立新瞬態證據才研究，否則轉M216。M34 verified及原門檻保留。


2026-12-13 M0R215 異質擴散率球殼瞬態獨立特徵模態已發布並讀回：8歷史32運行31518步，溫度與帳本8/8通過，界面熱流6/8，反向材料組兩符號最細相對誤差7.11575%超過事前5%門檻，PARTIAL_FAIL保留。38選定測試、兩次科學重演一致；解析衰減係數重用中位比.50778138、5/5較快，僅診斷選用。未改原生或E129。依LATEST.json恢復M34及M215累積包（1178及2376內部校驗）；下一步M216有限孔隙水/固體帳本，有相容證據才研究，否則M217。M34 verified及原門檻保留。


2026-12-13 M0R216 多密度孔隙水獨立帳本已發布並讀回：309案例927角色驗證1372窮舉、18選定測試、兩次科學輸出一致；水與固體精確守恆，231排出507補水446未滿足需求。固定宣告孔隙率及瞬時排出假設，非水文速率或地形回饋；組合索引與整數容量中位比.86739242、5/5較快，僅診斷選用。依LATEST.json恢復M34及M216累積包（1178及2387內部校驗）；下一步M217相機獨立共同時間活動排程，再M218。M34 verified及原門檻保留。


2026-12-13 M0R217 相機獨立共同時間活動排程診斷已發布並讀回：80獨立案例、960共同時間屏障、13534事件回執、整數守恆殘差0、8選定測試、兩次科學輸出一致。僅略過明確零速率，不略過任何必要時間步；稀疏/密集中位耗時比.55060/.93476，各4/5較快。非原生啟用或全球效能。依LATEST.json恢復M34及M217累積包（1178及2397內部校驗）；下一步M218整合成本與配置評估。M34 verified及原門檻保留。


2026-12-13 M0R218 長歷史整合研究已發布並讀回：4x3/4x9/8x9獨立域、120提交752階段27視圖，8選定測試、兩次科學摘要相同。五組同工作量配對，joined/standard中位比.922044/.952128/.979203，wire/joined 1.056407/.978895/.983919，跨規模門檻未通過，記憶體追蹤逾時保留，無新採用。依LATEST.json恢復M34及M218累積包（1178及2417內部校驗）；第十一批有界結果收尾，第十二批暫定613，下一步M219原始准入與依賴證據稽核。M34 verified及原門檻保留。


2026-12-13 M0R219 原始准入依賴稽核已發布並讀回：26列（M0含LC07共15、M1共11）、42份不同審查文件88引用、原始四CSV與規格ZIP相同、21選定測試、兩份稽核輸出相同。索引雜湊局部比.476455、5/5較快，非引擎加速。保留M07/M22既有深時與WGS84證據及全部原門檻。依LATEST.json恢復M34及M219累積包（1178及2431內部校驗）；下一步M220新獨立固定床簡單波參考，先確認相容及預登記，無新證據則輪轉。M34 verified不變。


2026-12-13 M0R220 非線性週期簡單波研究已發布讀回：原12步時間試驗被既有CFL門檻拒絕，保留失敗；另預登記安全步序，14運行1680步、空間4/4與時間自收斂4/4，最細水深/流量相對誤差8.87190609e-5/7.77722890e-4，14選定測試、兩次輸出相同。全濕平床限定，非乾濕或斜向准入；參考格邊重用中位比.488083，5/5較快、記憶體略增，僅選用。依LATEST.json恢復M34與M220累積包（1178及2446內部校驗）；下一步M221獨立乾濕/正值守恆控制，無新證據則輪轉。M34 verified及原門檻不變。


2026-12-13 M0R221 separating-state vacuum 已完成有界診斷與發布：4組582步、18選定測試、兩次科學輸出逐位元一致；正值/守恆及聯合細化通過，但解析乾區寬0.08m、所有網格均未形成閾值乾區，保留缺口。參考對稱重用僅 opt-in，5組中4組較快、中位比.567012。依 LATEST.json 恢復 M34 與 M221 累積包（1178及2458內部校驗）。下一步 M222 獨立 T04/T05 有限水與泥沙共同帳本相容性；原門檻與 M34 verified 不變。


2026-12-13 M0R222 有限水與泥沙共同帳本相容性研究已發布：240組指定通量案例、704非零泥沙界面交換、48子網格耗盡、120均勻濃度聚合一致、96非均勻濃度輸運與合併不交換、4拒絕、33選定測試、兩次科學輸出一致、精確守恆殘差0。幾何重用中位比.910561、5/5較快、僅診斷選用。依LATEST.json恢復M34與M222累積包（1178及2470內部校驗）；非真實SWE通量、侵蝕或AMR准入。下一步M223原生共同時間與可恢復交易前置，保留完整事件重演。M34 verified及原門檻不變。


2026-12-13 M0R223 原生共同時間發布與可恢復交易前置已發布：2/4獨立域各3屏障、18基準原生提交108階段、8實際程序退出均恢復、18拒絕、19選定測試、兩次完整科學輸出相同。固定完整水命令計畫，未知活動拒絕；部分本地提交不提前發布，非全球原子物理交易。批次稽核中位比1.032511、0/5較快，不採用。依LATEST.json恢復M34與M223累積包（1178及2485內部校驗）；下一步M224獨立固定或變化河床參考，先平衡與守恆，未准入地形回饋。M34 verified及原門檻不變。


2026-12-13 M0R224 外部指定時間變化仿射床面前置已發布：36組84步、兩組靜水對照、6/6時間積分驗收、21選定測試、兩次科學輸出一致；最細中點流量相對誤差不超過1.241%，核心水深漂移0，守恆殘差4.337e-19（各自SI單位）。參考積分重用中位比.422943、5/5較快，非原生求解器加速。依LATEST.json恢復M34及M224累積包（1178及2496內部校驗）；未准入泥沙或床面能量雙向回饋。下一步M225共同世界快照、未知支撐唯讀連接及相機獨立版本失效。M34 verified及原門檻保留。


## M0R225 publication readback
M0R225-snapshot fc0b836cddae455cfe9fab39d29e7a1b58e0d2a2, parent 290899504759a838480e3fda640c88c6acdcb346, tree eaf7e281f00bfb2ac93d094939e48f8f8aa950ca. M34/M224 outer SHA and 1178+2496 inner checks and original v0.11 SHA matched. Two 2/4-domain histories, six barriers,18 native commits,270 independent point observations,90 unknown support,114 outside,66 hits; 32 science rejections, two partial old-view matches,16 selected tests incl three new,two identical science outputs. Initial zero interval rejected; identity projection uses one synthetic ns computational endpoint only. Trusted metadata pins, explicit unknown, full native audit, read-only rows; no inferred physical stock, native/runtime/real DEM admission, concurrent writer or full suite. Batched diagnostic median .9492114199,5/5 wins, peaks809964->810956 bytes; explicit opt-in only. 14 archive additions,2510 checks; M0R225_snapshot_LOCAL.zip 156824974 bytes SHA256 0cbe9010481f43dd90de1f8be191da890f6e34c011f5b941f2a283c69dfb5f6d byte-identical Library readback. Six public additions plus manifest read back,2525 entries retain2519 old. Next M226 distinct independent compatible cross-cycle reentry; preserve M170/M181/M183 blockers, rotate if absent. M34 verified and all original gates/history unchanged.


## M0R226 publication readback
M0R226-packet 9818611fc30236d8964d5b3477138165a24f7f1a, parent fc0b836cddae455cfe9fab39d29e7a1b58e0d2a2, tree 7d90f13d5a3704e90af90f38c1952effd434d725. M34/M225 outer SHA and 1178+2510 inner checks plus original v0.11 SHA matched. 300 synthetic cases,9653 exhaustive k observations,162 empty; six M181 actual histories replayed,12 native commits/84 stages/30 rejections, unchanged DBs. Three fresh cases have zero finite resource upper bound despite water-only minima 45/45/38 native 1400 ng packets; three existing events preserved. Initial passing unit test mislabeled five-packet batch, corrected and retained, science unchanged. 15 selected tests incl four new,two identical science outputs. Modular diagnostic median .4922055393,5/5 wins, peaks48528/48528; opt-in only. No actual extra growth, new rain, rate, physical time, full reentry, native or formal admission. 12 archive additions,2522 checks; M0R226_packet_LOCAL.zip 156883365 bytes SHA256 ea34340f7a7d4a14ee2977a4188574a55bfbad1f9ec1119305e78eb24e70d1d7 byte-identical Library readback. Six public additions plus manifest read back,2531 entries retain2525 old. Next M227 compatible minimal natural closed-loop common-time convergence or distinct independent prerequisite; preserve M170/M181/M183/M210 blockers. M34 verified and all original gates/history unchanged.


## M0R227 publication readback
M0R227-ring 92f8c4b59654f42931e5b801c038c8327c77fa17, parent 9818611fc30236d8964d5b3477138165a24f7f1a, tree 18640adef6590f26d3ad0eee75ac615e0de9b905. M34/M226 outer SHA and 1178+2522 inner checks plus original v0.11 SHA matched. Isolated three-store linear ring 30 primary runs/744 steps,10 equilibrium/248 steps,4 tiny/15 steps;6/6 strict convergence, finest normalized L1 .006928081160780718 max, exact water closure, max integer-discrete L1 7.259592068600057 ng under 6*n bound, tiny stall and serial immediate-spending controls retained. 26 selected tests incl four new,two identical science outputs. Reference recurrence median .8623388201613128,5/5 wins,peaks630072->630224 bytes, explicit reference-only opt-in. No true natural cycle, native/runtime or formal admission. Six public additions plus manifest read back,2537 entries retain2531 old. 11 archive additions,2533 merged checks. Full cumulative ZIP locally verified 157039488 bytes SHA256 7b20eaaeb2a39787575b2951ab2f79169bd91c720330c7ce330a62f09fd23f7a; Library full upload rejected storage limit, no deletion. M0R227_ring_DELTA.zip 128340 bytes SHA256 8cf4532fc58f637e63e4cae46abe4ff403c472683d29d58bee5c75f5f454a20a persisted and byte-identical readback, merged M226+delta all 2533 entries content-identical to local cumulative ZIP, merged manifest SHA256 d1035ae59e3bff524683fc6eb53d7e9f448b7ba1f7a76c1fa9c1e1060f9c16c7. Restore M34+M226+delta before M228; do not treat delta as standalone cumulative. Next M228 batch integration regression/cost/gate and allocation review. M34 verified and all original gates/history unchanged.


## M0R228 publication readback
M0R228-batch12 ead3814d39e7fa11f188751a9ba5126942e76b6d, parent 92f8c4b59654f42931e5b801c038c8327c77fa17, tree 2943a3aad9acd76144a22eb37bb656f1d232bfa3. M34/M226/M227 delta 1178/2522/11 checks and merged 2533 and original v0.11 matched. 39/39 Batch12 modules,17/17 integration/admission,3/3 recovery tests,8/10 historical; total67/69 selected, W03 shear and W04 oblique failures reproduced. Nine initial loader errors retained and corrected by command only; new verifier protocol frozen before new verifier test/cost, not retroactive regression preregistration. No full suite or formal promotion. 3711 files/473813799 bytes identical verification output twice, streaming median .8117750273253543,5/5 wins, peaks70155166->2026339 bytes; optional recovery tool only, not solver/global performance. Six public additions plus manifest read back,2543 entries retain2537 old. 38 archive additions; M0R228_batch12_DELTA.zip 54813 bytes SHA256 d031b8a358dcab39d4a4a884bc46ed5a549644bd134070e3024d8b3018502141, Library readback byte-identical, merged 2571 checks manifest SHA256 93f4fb98a947130957e707f825dc7e1eb9823febec36c622f2a86bb1c65865f3. Restore M34+M226+M227 delta+M228 delta; no deletion. Batch12 ten bounded outcomes complete; provisional Batch13 523, M229 independent geometry prerequisite conditional; next review M238. M34 verified and all original gates/history unchanged.


## M0R229 publication readback
M0R229-ellipsoid 94ebe9587621a85f8f1601c00ab59aee60aabf3c, parent ead3814d39e7fa11f188751a9ba5126942e76b6d, tree d9ab7cbe72a71c3356cc69dbeff96e51d9ab2aa0. M34/M226/M227/M228 outer and 1178/2522/11/38 inner checks, merged2571 and original v0.11 matched. Nominal WGS84 geodetic rectangles:110 independent reduced-latitude quadrature references,80 split/seam,648 parent checks,648/16200 global cells; max independent relative error6.166830670439399e-16; global area510065621724088.44 m² vs independent closed expression510065621724088.5;47 selected tests incl4 new, two byte-identical science outputs. Per-call latitude band cache median .48648274154484783,5/5 wins,peaks523688->530200, opt-in only. No arbitrary polygons, terrain area, cube-face topology, stock remap, formal E004/E013–015 or actual DEM admission, full suite or native changes. Six public additions plus manifest read back,2549 entries retain2543 old. 14 archive additions; M0R229_ellipsoid_DELTA.zip 26221 bytes SHA256 eefe7a06f20daced2bf2c33ac7737529245340d0817d2b3c70468c94370fb2e1, Library readback byte-identical, merged2585 manifest SHA256 9a036ef8e8a8c17a2e0c9e83d5a7716d4157814e9ec1fd9987e5386c4bf7718e. Restore M34+M226+M227/M228/M229 delta chain. Next M230 distinct independent historical shear/oblique reference or rotate M231. M34 verified and all original gates/history unchanged.


## M0R230 publication readback
M0R230-shear 83f4b804186e1bc55dbe754a886a356d1fc86844, parent 94ebe9587621a85f8f1601c00ab59aee60aabf3c, tree 5de763ad304207ddf7833ed9a79c6cdabed3ae01. M34/M226/M227/M228/M229 outer and 1178/2522/11/38/14 inner checks, merged2585 and original v0.11 matched. Original 16/32/64 .3s translating shear trial timed out, no verdict; supplemental frozen 8/16/32 .03s,24 runs/56 steps,8/8 refinement sequences,8 selected tests, two identical science outputs. Finest first order normalized perturbation error .0297223–.0307658, MUSCL-RK2 .0021656–.0022656; damping dominates short fully wet cases, not general proof. Reference-only cache median .3710428372,5/5 wins, peaks1845552->186160, opt-in only. Six public additions tree and readback match local blobs (experiment retry matched),2555 manifest entries retain2549 old. 17 archive additions; M0R230_shear_DELTA.zip 11616 bytes SHA256 3d4dff29322f5204dfadf551dfb07e8c752229c3c8b48d151ab61ff8291e2566, Library byte-identical readback, merged2602 manifest SHA256 db339c1f34ef28e5c81abd7d3878f9feab9efc9bc6dfda18d51e9736141a3a7c. Restore M34+M226+M227/M228/M229/M230 delta chain. Next M231 distinct dry topology or tiny-water control, rotate M232 if absent. M34 verified, M53/M57 historical FAIL and all original gates unchanged. No native or formal admission, no main/force/paid compute.


## M0R231 publication readback
M0R231-pockets c7746e2e69fe6cdb28e39fe8fe4438a2f06465d0, parent 83f4b804186e1bc55dbe754a886a356d1fc86844, tree 45593296cc61709009cb9700c0ab4b48db966cfd. M34/M226/M227/M228/M229/M230 outer and 1178/2522/11/38/14/17 inner checks, merged2602 and original v0.11 matched. Static strict-positive unit-width piecewise-linear wet pockets: 1008/1008 exact geometry and mass ledger,1227 pockets,274 disconnected cases,255 wet pockets floor zero ng,25 aggregation-floor gap cases max2ng. Equal volume does not identify connectivity, fractional remainder is diagnostic not physical redistribution. 10 selected tests, two identical science outputs. Same-profile repeated stage cache median .050096333910576336,5/5 wins,peaks1060360->52772, opt-in only. Six public additions tree and readback match local blobs,2561 manifest entries retain2555 old. 10 archive additions; M0R231_pockets_DELTA.zip 8710 bytes SHA256 2b0761c5fcccc0937a7ef9bed88d7d19df6cf794c8e5f9f717863f0c47f4448e, Library byte-identical readback, merged2612 manifest SHA256 2be1b07574dcf279c99b20b3116568736c24b1b5749ae4b6de0d7ac9f8edbbed. Restore M34+M226+M227/M228/M229/M230/M231 delta chain. Next M232 common-time publication/recovery contract independent failure injection or version-consistency prerequisite, rotate M233 if absent. M34 verified, M221/M227 and all original gates unchanged. No dynamic wetting, native or formal admission, no main/force/paid compute.


## M0R232 publication readback
M0R232-request 62e54a875ab10b85e685df62c655b173d12e0032, parent c7746e2e69fe6cdb28e39fe8fe4438a2f06465d0, tree 8b1703346f3a2d5950b20902655980dcc341f64c. All seven parent archives outer and 1178/2522/11/38/14/17/10 inner checks, merged2612 and original v0.11 matched. External durable request identity, exact target and coordinator pin; exclusive single writer. Two domains, three barriers, six baseline native commits, five real process exits at request/intent/first/all/publish, all recovered exact full logical rows and receipts; old retry after publish never advances. 15 rejection observations, 9 selected tests, two identical science outputs. Indexed lookup median 1.0030594259771057,1/5 wins, traced peaks358589->359133, NOT_ADOPTED. Six public additions tree and readback match local blobs,2567 manifest entries retain2561 old. 13 archive additions; M0R232_request_DELTA.zip 25448 bytes SHA256 85b1c14b80a395306302b77e0bfaf20ea97e10d5d0b7cb025881fe52088ff736, Library byte-identical readback, merged2625 manifest SHA256 c3e477500c0ec07d64bcd580033d84351cfcf6b58d2d0cfc0638a8afefe8afe6. Restore M34+M226+M227/M228/M229/M230/M231/M232 delta chain. Next M233 independent compatible T04/T05/T06 finite exchange/terrain/energy prerequisite, rotate if absent; retain M222 noncommutation and M224 external bed forcing. No production activation, concurrency, power loss, distributed consensus or native changes; M34 verified and all original gates unchanged. No main/force/paid compute.


## M0R233 publication readback
M0R233-work 8b0adff26bcd708e0af88dc03f428cde8ac2298d, parent 62e54a875ab10b85e685df62c655b173d12e0032, tree 2d25ea2250cf1d907a36ad00b3247c4e09f6482a. Eight parent archives outer and 1178/2522/11/38/14/17/10/13 inner checks, merged2625 and original v0.11 matched. Prescribed fixed-area impermeable two-layer column gravitational potential: 504 cases,1008 exact column checks,501 omitted-displacement counterexamples,502 split-order attribution differences,13 selected tests, two identical outputs. Fixed receiver density in unequal-density cases is an imposed constitutive assumption, not material identity, solid volume conservation, conversion work or validated sediment transport. No coupled hydro, kinetic/thermal or total energy closure. Coefficient cache median .8931861454369359,5/5 wins, traced peaks574212->575692, opt-in diagnostic only. Six public additions tree and readback match local blobs,2573 manifest entries retain2567 old. 10 archive additions; M0R233_work_DELTA.zip 9205 bytes SHA256 0c8c8c965e8df2c072944acab4d9675a0dffd83f9fc4020c78bc51a3c8364867, Library byte-identical readback, merged2635 manifest SHA256 90e8dae3939d4eca460564377253513ffa83533b12b65e5c4a755e0720ccd7d1. Restore M34+M226+M227/M228/M229/M230/M231/M232/M233 delta chain. Next M234 independent geographic support/invalidation or actual DEM prerequisite, distinct from M225/M229, rotate if absent; retain DEM blockers and M222/M224 limitations. M34 verified and all original gates unchanged. No runtime/native activation, main/force/paid compute.


## M0R234 publication readback
M0R234-support fe79197f8d6f82c4f20aeb83f8bb9c248668345d, parent 8b0adff26bcd708e0af88dc03f428cde8ac2298d, tree 93593ccfd8344abf2ab012e01f7c039cc6398d01. Nine parent archive outer hashes and 1178+2635 inner checks, restored files and original v0.11 matched. 36 declared synthetic parents,12 transitions,432 aggregation/partition checks,33 changed-parent versions,399 unchanged rows reused,35 known-zero and 1 all-unknown observations,14 rejection observations. Initial identity failure retained and corrected without threshold change; 15 selected tests and two identical outputs. 648-parent sparse update median .007468195066575715,5/5 wins, traced peaks1817608->98424, opt-in diagnostic only. Six public additions tree and readback match local blobs,2579 manifest entries retain2573 old. 16 archive additions; M0R234_support_DELTA.zip 11782 bytes SHA256 4a0c3e801764f164ec50bd1a8e97c3fa75d248c80ac18c70cff15e2f7a0442ea, Library byte-identical readback, merged2651 manifest SHA256 c5627b23c60702ff48410842b87973f257810a84126c8cac1af2d5d6183f5725. Restore M34+M226+M227–M234 delta chain. Next M235 distinct independently verifiable water/air/soil/vegetation nutrient/energy interface, rotate if absent; preserve M226 and DEM blockers. No actual DEM, concurrency, persistence, stock remap, new independent area validation or global runtime claim. M34 verified and all original gates unchanged. No runtime/native activation, main/force/paid compute.


## M0R235 publication readback
M0R235-nitrogen 04eab286ad6f1a9dffd8c97d1b4484b217d86711, parent fe79197f8d6f82c4f20aeb83f8bb9c248668345d, tree 540bf269cdc9c061f32ada6c0916b7884e592446. All 10 parent archives outer and 1178+2651 inner checks, original v0.11 matched. Synthetic prescribed elemental N branching: 75 runs/1860 steps,13 strict refinement,2 stationary controls, max finest normalized L1 .005801103657115357, exact integer N ledger. 30 selected tests incl4 new, two identical science outputs. Initial clock assertion strengthened to enumerate all receipt indices; initial evidence retained, output unchanged. Arithmetic median .1718247118171438,5/5 wins, traced peaks3384312->3384024, opt-in only. 7 public additions and manifest readback match, 2586 entries retain 2579 prior. 15 archive additions; M0R235_nitrogen_DELTA.zip 199478 bytes SHA256 5f5e146adcc8364da9d8554c3cff364b8a9151211e0ad61b4586512df121489a, Library byte-identical readback, merged2666 manifest SHA256 17923d1b3862c65c09a85bd46e8b8da8057e0183c813db69bc80c233fe48640b. Restore M34+M226+M227–M235 chain. Next M236 independent long incremental recovery integrity and rejection. No chemical species, energy closure, measured rate, physical reentry, native/runtime activation or full suite. M34 verified and all prior blockers unchanged. No main/force/paid compute.


## M0R236 publication readback
M0R236-chain 0124a71daee5b3435ba50e59a007d89cfebc06f8, parent 04eab286ad6f1a9dffd8c97d1b4484b217d86711, tree 130079d057cbdf3141c15f55a7232e1fb7ea3355. Eleven parent archives with pinned outer hashes and 1178+2666 inner checks, original v0.11 matched; independent extraction oracle, two identical outputs. 8 selected tests (5 new,3 historical),17 rejection subcases. Initial cost command timed out and was retained; segmented identical workload five paired calls and separate traced peaks completed; median .7671228254750404,5/5 wins,183502670->8181375 bytes; optional preflight tool only. Trusted complete ordered pins/quiescent local ZIPs; no hostile extraction sandbox, case-insensitive filesystem contract, concurrent mutation, atomic install or scientific promotion. Eight public additions read back plus manifest,2594 entries preserve2586 prior. 16 archive additions; M0R236_chain_DELTA.zip 14737 bytes SHA256 99dc0e5bbd3c4e60be6969eca7920e500b717c0a6489a7367f30a745f756d262, Library readback byte-identical; merged2682 manifest SHA256 7b48e4e6d5d15531e9bda721b4e70fed54c003f16b0baad2cb3ba5a12158d547. Restore M34+M226+M227–M236. Next M237 conditional distinct compatible natural reference or rotate M238. M34 verified and original gates/history unchanged. No main/force/paid compute/runtime.


## M0R237 publication readback
M0R237-recycle 4a85f7f3aa81be0d8f63e62048da2c1cd0b22662, parent 0124a71daee5b3435ba50e59a007d89cfebc06f8, tree 6d4193739483368324ec76e22cd9ab7105845254. Twelve parent archives outer and 1178+2682 inner hashes, original v0.11 matched. Distinct synthetic nonlinear two-pool elemental N growth/recycle, no native reentry. 90 primary runs/4464 time steps, 1380 small rational checks, exact integer closure, 17 strict refinement and one stationary sequence, maximum finest normalized L1 .0023567894796802918. Tiny stall, opposing transfers, zero biomass/available N controls retained. 17 selected tests (5 new,12 historical), two byte-identical science outputs. Five matched alternating pairs median .11557857714372953,5/5 wins, traced peaks2949992->2654816 bytes; explicit diagnostic opt-in only. Six public additions and manifest read back,2600 entries preserve2594 prior. Twelve archive additions; M0R237_recycle_DELTA.zip 304970 bytes SHA256 441b23d2f15619c8efce4fa7d088097dd066f9c752d9b4c6336a81366c4e2f85, Library byte-identical readback; merged2694 manifest SHA256 5a39cbd4fba64cb27c427df0fa4111d66b320736193b8f8eb7d37dabc3a1d453. Restore M34+M226+M227–M237. Next M238 segmented integration, cost and allocation review. No actual chemistry, water, energy, calibrated rates, native/runtime activation, full suite or physical second cycle. M34 verified and all original gates/history unchanged. No main/force/paid compute.


## M0R238 publication readback
M0R238-batch13 4b50154c64d8f2978fbc12b8c455b6ac0b4b71a0, parent 4a85f7f3aa81be0d8f63e62048da2c1cd0b22662, tree 6b9ccf1c3e30e0bffb6ec6451c5a754eb29ce868. Thirteen parent archives, all outer pins and 1178+2694 inner payloads verified; original v0.11 pin matched; 3872 listed parent payloads unchanged after regressions. Selected M229–237 40/40, integration 28/28, W03/W04 8/10; historical shear and oblique gate failures reproduced. Four new audit tests passed, total80/82 selected, not full suite. Two identical audit outputs, shared per-test parser; matched index median .9967845342999123,3/5 wins, traced peaks39218->40690 bytes, NOT_ADOPTED. Eight public additions and manifest read back,2608 entries preserve2600 prior. 31 archive additions; M0R238_batch13_DELTA.zip 23657 bytes SHA256 8b09cdfb672b241e4f1b5e3c469dc3f4c47b6158545e756881fca0e4dd6de4c2, Library byte-identical readback; merged2725 manifest SHA256 813963fb150744a171da70a6b55a8355fb3eee892e114c3874ff947e37453d48. Restore M34+M226+M227–M238. Batch13 bounded research complete, Batch14 provisional523 retains 50/20/30 under approved policy; focus original independent prerequisites, next M239 conditional fixed-bed continuum reference or rotate. M248 review. No formal promotion, full-suite claim, runtime/main/force/paid compute. M34 verified and all original gates/history unchanged.


## M0R239 publication readback
M0R239-standing 43c315fb9d9f046ad672ee35059ae710b7c070e2, parent 4b50154c64d8f2978fbc12b8c455b6ac0b4b71a0, tree 0f1221ed3844ba2abeb3353a35675eed2a35444e. Fourteen parent archives, all outer and 1178+2725 inner checks, original v0.11 matched; all 3903 parent payloads unchanged after selected tests. Distinct linearized axial/diagonal periodic fully wet standing gravity wave, unchanged first-order spatial Rusanov, Euler/RK2. 36 runs/608 steps; 4/4 spatial,4/4 temporal vs independent linearized semidiscrete,4/4 amplitude screens; depth quadrature and linearized flux stencil derivative verified. Finest continuum normalized L1 .0348402–.0821744 (not formal M1); max stage CFL .3132108855, ledger residual <=3.5527136788e-14 in respective SI. 18 selected tests incl5 new, two identical full science outputs. Reference-only phase cache median .3985228749834472,5/5 wins, traced peaks7014360->7074992; explicit opt-in. Six public additions and manifest read back,2614 entries preserve2608 prior. Sixteen archive additions; M0R239_standing_DELTA.zip 47886 bytes SHA256 9132dfd265d6b440dbf251bd5b61222a9123b25070dc06aaa4c5968a40aca3b4, Library byte-identical readback; merged2741 manifest SHA256 d8b4b088042fb17930c0375be698fc7cad521b57c16f36241e9cfdbe92ef1e8a. Restore M34+M226+M227–M239. Next M240 six-face topology conditional distinct prerequisite. Not exact nonlinear SWE, dry front, terrain, physical admission or full suite. M34 verified and original gates/history unchanged. No main/force/paid compute/runtime.


## M0R240 publication readback
M0R240-cube 6179452980fbece7ffdabd798563f9b59924f25d, parent 43c315fb9d9f046ad672ee35059ae710b7c070e2, tree a533e4c276db3370a95ae94e058f2cccec92d0bf. Fifteen parent archives, all outer and 1178+2741 inner checks, original v0.11 matched; all 3919 parent payloads unchanged after tests. Nominal static radial six-face topology, seven sizes,8154 cells,32616 directed checks,1560 cross-face incidences,8154 center identities,130464 child directed checks,32616 parent edges each two child crossings,8976 cross-level vertex ray observations. Independent shared-edge enumeration uses same declared frames; reciprocal orientation, connectedness, Euler=2, corner valence pass. 37 selected tests incl5 new, two identical science outputs. Direct adjacency median .14390119550346922,4/5 wins (one loss retained), traced peaks9762040->3203992; explicit opt-in only. Six public additions and manifest read back,2620 entries preserve2614 prior. Fourteen archive additions; M0R240_cube_DELTA.zip 13165 bytes SHA256 20d37217e8446381c000467c98037acfe049e7aebcade462aa08753980b8bc70, Library byte-identical readback; merged2755 manifest SHA256 c19f43d3f8d65486dec1cb8c0631d619de41206bc193aa75e42fe3313bd43921. Restore M34+M226+M227–M240. Next M241 independent coastal connectivity/stock reference or rotate. No actual metric, vector transport, mixed-level AMR, DEM, ENU, stock remap, formal admission or full suite. M34 verified and original gates/history unchanged. No main/force/paid compute/runtime.


## M0R241 publication readback
M0R241-spill d08ba49a189e4c59a2999e3b6b6a97c0f86a9d72, parent 6179452980fbece7ffdabd798563f9b59924f25d, tree 5081d517e6bb3d91b878c36a7aad92464d1b4f1a. Sixteen parent archives, all outer and 1178+2755 inner checks, original v0.11 matched; all 3933 parent payloads unchanged after tests. Static strict seed-connected geometric capacity,120 grids,2605 exact ordered independent flood comparisons and external ledger checks,189 positive gaps in84 grids,max1367 mm3; closed single-stage capacity gap counterexample retained. No actual flow, stock remap, DEM or natural sea-level coupling. 45 selected tests incl5 new, two identical science outputs. Matched threshold construction and query median .29533677574261313,5/5 wins, traced peaks1866672->1572616; explicit opt-in. Six public additions and manifest read back,2626 entries preserve2620 prior. Eleven archive additions; M0R241_spill_DELTA.zip 60273 bytes SHA256 4afd5c12e9c4e20a907f642ad3e51c1953055783db46982588a5f740dcbcb634, Library byte-identical readback; merged2766 manifest SHA256 8bffe3835ff2024a8184f748ad87cdbb7d08311705312755281e6a961ae2bf2f. Restore M34+M226+M227–M241. Next M242 distinct authority event/recovery prerequisite or rotate. M34 verified and all original gates/history unchanged. No main/force/paid compute/runtime or full suite.


## M0R242 publication readback
M0R242-request-pin 9309622e88755e983f2b2159d509991e46508f42, parent d08ba49a189e4c59a2999e3b6b6a97c0f86a9d72, tree 0fc9398c785d9a401744414b437ea21ccd55e25b. Seventeen parent archives, all outer and 1178+2766 inner checks, original v0.11 matched; all 3944 parent payloads unchanged after tests. Independent trusted ordered request IDs and published ledger pin, read-only full M232/M223 audit; 2/4 domains,18 baseline native commits,28 read observations,5 actual process exits and recovery through unchanged adapter;6 coherent rename/swap/reconstructed-log counterexamples accepted by old audit rejected by external pin,33 other rejection observations. Initial science and supplemental control retained. 17 selected tests incl5 new, two identical full science outputs. Matched 12 receipt queries repeated audit vs one quiescent audit median .08471501641980177,5/5 wins, traced peaks1442183->941414; explicit opt-in. Seven public additions and manifest read back,2633 entries preserve2626 prior. Seventeen archive additions; M0R242_request_pin_DELTA.zip 192965 bytes SHA256 6333d50896289b048dcd52afd530e2ad3333bfea89202a6470b758c1c0a3e3a9, Library byte-identical readback; merged2783 manifest SHA256 f510a8ee617bee47ef957f367f89d6729faa95a528cd5705ab0ea4aff7095d7a. Restore M34+M226+M227–M242. Next M243 distinct W04/T04 dry-wet oblique hypothesis/reference or rotate M244; M221 failure retained. No concurrent isolation, signature, loss of trusted pins, malicious whole-store rewrite, distributed atomicity, power-loss, formal admission or full suite. M34 verified and all original gates/history unchanged. No main/force/paid compute/runtime.
