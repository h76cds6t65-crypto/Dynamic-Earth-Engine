# 山河與人 v1 ｜ 遊戲原型

## 2026-12-31 電腦版

點選[啟動說明與遊戲畫面](desktop/README.md)。八卷地圖都能按 Alt + K 查看家族樹，模型館可檢視 470 件 GLB。請完整解壓遊戲分支，保留[原始交付](../../deliveries/shanhe-20261230/README.md)。[本次實測](desktop/proof/results.json)與下列初版測試分別記錄。

這份原型把「在地圖上看千年興衰」與「在一個家裡過一生」連在一起。原作由 Claude 按專案擁有者的需求製作。2026-12-26 收錄為獨立開發候選，尚未接入 I73 世界主程式。引擎准入仍為 [M1 NOT_ADMITTED](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/handoff/CURRENT.md)。

[**地圖存檔修正與測試**](audit/STORAGE.md) · [初版整合審查](REVIEW.md) · [重現方法](audit/README.md) · [測試數據](audit/results.json)

地圖模式已隔離不同的氣候與戰爭歷史，重開後仍會辨識第 241 筆以前的收據。舊版地圖存檔保留原樣，不會自動匯入。獨立版的存檔格式與玩法維持不變。

## 先玩《河谷一年》

下載這個分支的 ZIP 並解壓，進入 `games/shanhe-v1/page`，在電腦瀏覽器直接開啟 [human.html](page/human.html)。可以過一生、走進一塊地、管理政體，或讓兩個村子共用一條河。存檔留在瀏覽器，請勿用正式世界存檔測試。

## 兩村一河 · 電腦版試驗

開啟 [villages.html](page/villages.html)，保留旁邊的 villages-data.js。初始畫面在第 19 旬。點「無洪水」和「有洪水」比較兩村存糧與沈家飯桌。拖曳時間軸回到旱季，切換上游取水上限，看看下游分到多少水。四條歷史均為離線合成試驗，沒有讀寫玩家存檔。[測例、帳本和驗證方法](audit/VILLAGES.md)

## 在電腦上看水情

同一目錄開啟 [river.html](page/river.html)。按「漲水」，點一塊地，或用方向鍵切換地塊。右邊會顯示水深、河床高程和相鄰水流。用滾輪縮放，放大後拖曳平移。「進入《河谷一年》」會開啟原本的獨立人物版。

![河谷水情簿的合成示例，選中第 12 格](audit/river-desktop.png)

展開「查看兩塊試驗田的平均水深」，可比較兩個 1 m² 樣區。資料不完整時不估算。試驗田用來核對位置和單位，與「兩村一河」的合成大田分開。

內建三個水位都是**合成示例**。有權限的操作者可另行匯入引擎篩選後的單次觀測，見[測試範圍與重現方法](audit/RIVER.md)。此功能不載入完整私人地圖、不改寫世界，也不改動原本的遊戲存檔。

## 開發與驗證

以下指令從 `games/shanhe-v1` 執行，使用 Python 3 和 Node.js。第一行核對這份公開副本。第二行檢查人物版是否能由原始碼重建。第三行執行不需要地圖資料的測試。

```sh
sha256sum -c SHA256SUMS.txt --quiet
python3 -B -c "from tools.build_web import build, B; assert build().encode() == (B / 'page/human.html').read_bytes()"
python3 -B -m unittest tests.test_valley tests.test_saga tests.test_tile tests.test_polity
```

- [src](src) 內是人物、地圖、社會與交易候選規則。[web](web) 與 [page](page) 包含對應的 JavaScript 版本。[tests](tests) 內有跨語言比對和回歸案例。
- [map.template.html](page/map.template.html) 是早期地圖模板。新版請從[電腦版](desktop/README.md)進入。原版的氣候、史料與字形處理見[資料說明](DISTRIBUTION.md)。
- [地圖匯出器](tools/export_map_frames.py) 需要舊版引擎模組。將 [M0R265](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/6d31221bfcb2c6d7d4821d5522d15a5c3212c1c0) 簽出到另一目錄，將該目錄加入 PYTHONPATH，執行 `python3 -B -m unittest tests.test_map_frame_export`。使用暫存的合成世界，限開發者診斷。勿將匯出結果用作玩家授權資料。
- [v0.11 對照](docs/V011_RECONCILE.md) 保留交付時的假設和缺口。原型文件中的歷史測試數字不能代替正式驗收。
