# 《山河與人》電腦版整合與驗證

2026-12-31　[開啟遊戲目錄](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/6f5df80f2d7892076a909560a18754e43f092b25/games/shanhe-v1/desktop)　·　[下載完整分支 ZIP](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/archive/6f5df80f2d7892076a909560a18754e43f092b25.zip)　·　[瀏覽器與家族樹結果](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6f5df80f2d7892076a909560a18754e43f092b25/games/shanhe-v1/desktop/proof/results.json)

## 還原與版本

完整解壓，保留原來的目錄。在根目錄使用 Python 3.9 或以上執行 `python3 games/shanhe-v1/desktop/play.py`。Windows 可雙擊 `games/shanhe-v1/desktop/start.cmd`。本輪使用 Linux、Python 3.12.16、Node.js 24.24.0、Chromium 131.0.6778.0。Windows 與實體 GPU 待驗。

[原件快照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/f3238619ae512874da8b7841946ad3a19ab0ab75/deliveries/shanhe-20261230)先於整合保存。公私兩庫各有 26 份資料、清冊、還原程式、說明及換行設定，共 30 檔。從公開端重新取回 217,100,787 位元組，核對分卷和 13 份原件 SHA-256，12 份 ZIP 的 CRC 通過。兩庫遠端各核對 479 筆路徑、大小與 Git 物件，含遊戲 449 檔。私庫以相同樹與物件編號驗證。沒有新增 Dots 異環境重播。

| 目錄 | 兩庫相同的 Git 樹 |
| --- | --- |
| games/shanhe-v1 | `a3cf51e343665309a554d8270b38ace3f99a1496` |
| deliveries/shanhe-20261230 | `2d5a80eb15c1c26d24bb96b9eff1438cf29ee78f` |

## 玩家操作與整合範圍

- **建置**　遊戲樹內清冊涵蓋其餘 448 個檔案。從 13 份原檔產生的網站 1,551 檔逐一驗證。本機伺服器依預設路徑重建，輸出清冊一致。首頁 21 條連結回應成功，原有草原、伊朗、北非和兩河展示入口皆可載入。
- **地圖與家族**　八卷各抽查一地，主君、縣令、商人和農家共 32 組都有家族節點。逐棵檢查 ID 唯一及畫布有內容。東亞以按鈕開啟，實測縮放、搜尋姓名、選取及返回選圖頁。八卷也測過 Alt + K。原始家族規則 8 項通過，Python 與 JavaScript 對照 816 筆無差異。地圖回歸關閉 WebGL，保留[先前地圖三維操作逾時紀錄](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/2174a60e79cfa170b07010909761d98eb4aba49f/CURRENT.md)。
- **三維模型館**　SwiftShader 小視窗逐件載入及渲染 470 件，另在 1366 × 768 測試篩選及近遠景切換。東南亞、伊朗、北非與埃及、東歐各取一件，拖曳後畫面改變，下載的 GLB 與目錄 SHA-256 相符，地區連結一致。沒有逐件人工畫質或效能驗收。
- **存檔與舊版**　八卷各 7 項，共 56 項通過，含 241 筆重開和重送。實際使用沈禾進入第一旬。舊版獨立人物網頁由原始碼重建後逐位相符，57 次狀態比對無差異，3 個受改動的存檔遭拒。兩村一河四種桌面尺寸共 144 次回讀一致。
- **正式狀態**　各卷各自模擬，館藏尚未全數放入城鎮。原型未寫入 I73，沒有新增正式物理驗收。部分[第三方條件](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6f5df80f2d7892076a909560a18754e43f092b25/games/shanhe-v1/DISTRIBUTION.md)仍待核實。

## 原有遊戲回歸

依[公開副本測試清單](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6f5df80f2d7892076a909560a18754e43f092b25/games/shanhe-v1/audit/public_tests.txt)分別執行 25 個模組。工作區維護前完成前 15 個模組，430 項通過、文字包測試 1 項跳過。未完成的科技模組不計入前段成績。維護後從同一遊戲提交取回後 10 個模組與相依檔案，以 Git 物件編號核對。後 10 個模組 238 項全部通過。兩段合計 668 項通過，1 項跳過。

文字包測試從遊戲目錄上一層尋找 packs。保留原結果，另在臨時目錄放入家族補丁解出的 5 個示例文字包，重跑文字模組，37 項全部通過。這 37 項與原測試重疊。

以下從完整倉庫根目錄執行，僅在新暫存目錄準備補驗資料。

```sh
set -eu
work=$(mktemp -d)
cp -R games/shanhe-v1 "$work/candidate"
python3 -B games/shanhe-v1/desktop/play.py --family-source "$work/from-patch"
cp -R "$work/from-patch/packs" "$work/packs"
(cd "$work/candidate" && python3 -B -m unittest -v tests.test_script_rules)
```

[整合版重建與測試命令](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6f5df80f2d7892076a909560a18754e43f092b25/games/shanhe-v1/desktop/README.md) · [舊版基線](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/6f5df80f2d7892076a909560a18754e43f092b25/games/shanhe-v1/audit/README.md) · [下一輪](../../WORK_IN_PROGRESS.md)
