# 《山河與人》電腦版

在東亞選一個縣，按 **Alt + K** 看一家人的傳承。左上角可以換地圖、開啟家族樹或進入三維模型館。人物視窗也能進入該人物的家族樹。

## 開始遊戲

1. 下載[公開遊戲分支 ZIP](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/archive/refs/heads/dev/shanhe-v1.zip)，完整解壓到較短的路徑。請保留同倉庫的 `deliveries` 和 `games` 兩個資料夾。
2. 安裝 Python 3.9 或以上。Windows 可在 `games/shanhe-v1/desktop` 雙擊 `start.cmd`。其他系統在倉庫根目錄執行下方指令。啟動程式只用 Python 標準庫，無需另裝遊戲套件。
3. 等待原檔核對完成。瀏覽器會開啟 [本機首頁](http://127.0.0.1:8765/)。遊玩時保持終端機開啟，結束時按 Ctrl + C。若連接埠已被使用，可在指令後加 `--port 8766`。請固定使用同一瀏覽器與連接埠，否則可能看不到原有存檔。

```sh
python3 games/shanhe-v1/desktop/play.py
```

![電腦版地圖選擇頁](proof/home.png)

## 可以探索什麼

- 八卷地圖包括東亞、東南亞、歐亞大草原、伊朗、西歐、北非與埃及、兩河流域、東歐。各卷沿用原作的地形、人物與時間設定。部分使用同一張底圖搭配不同擴充。草原卷可按 D 查看草原。
- 家族樹支援主君、縣令、商人和農家。能查找名字、追溯親人及查看人物。詳見[家族規則](kin/KIN_RULES.md)。
- 首頁另有《河谷一年》、《河谷水情簿》、《兩村一河》及地方圖鑑。河谷試驗預設使用合成資料。各卷歷史與收據分開保存，既有舊檔保留，不自動遷移。八卷尚未拼成一個同步世界，沒有向正式 I73 寫入。
- 模型館可搜尋、旋轉、縮放、重設視角及下載 GLB。含東南亞 86 件、伊朗 145 件、北非與埃及 173 件和東歐 66 件。部分模型有近遠景切換。三維顯示需要 WebGL 2。地圖場景保留原有素材，館藏沒有全部直接放進各縣。

![東亞地圖中的家族樹](proof/family.png)

![東南亞模型與操作面板](proof/gallery.png)

## 保存與重建

[原始交付](../../../deliveries/shanhe-20261230/README.md)保留 13 份檔案的全部內容。[清冊](../../../deliveries/shanhe-20261230/manifest.json)列出 26 份資料的順序、大小及 SHA-256。啟動時會自動驗證及還原，遇到損壞就停止。不同版本的同名檔案由各區獨立組裝，避免互相覆蓋。輸出預設只保存在暫存目錄。完整原始碼與原件可另用原始交付中的 `restore.py` 取回。

在倉庫根目錄使用以下指令可匯出網站和家族補丁原始目錄。請選用不存在的輸出目錄。網站須透過本機 HTTP 開啟。原包附帶的第三方資料條件、署名及用途限制仍適用。請先閱讀原始交付的來源說明及 [three.js 授權](THREE-LICENSE.txt)。

```sh
python3 games/shanhe-v1/desktop/play.py --build atlas-build
python3 games/shanhe-v1/desktop/play.py --family-source family-source
```

## 開發驗證

[測試結果及範圍](proof/results.json)記錄 Linux 上的 Chromium 131、Node.js 和 Python 實測。地圖回歸關閉 3D，模型館另用 SwiftShader 測試。Windows 啟動器與實體顯示卡仍待實機測試。以下測試另需 Node.js、Python Playwright 及 Chromium。瀏覽器測試可在輸出目錄參數之後指定 Chromium 執行檔。

```sh
python3 games/shanhe-v1/desktop/tests/storage.py atlas-build
python3 games/shanhe-v1/desktop/tests/maps.py atlas-build
python3 games/shanhe-v1/desktop/tests/gallery.py atlas-build
cd family-source
python3 -m unittest tests.test_kin
python3 -m tests.fuzz_kin 100 20261230 | node tests/check_kin.js
```

若要重建模型館，使用 three 0.180.0 和 esbuild 0.25.9，在本目錄下讓兩者可供解析後執行 `esbuild viewer.js --bundle --minify --outfile=site/gallery.js --legal-comments=inline`。保留 three.js 授權檔。
