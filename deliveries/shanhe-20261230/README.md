# 《山河與人》原始交付 · 2026-12-30

這裡保存整合前收到的全部 13 份原檔，共 217,100,787 bytes。包含完整 v1.3、地圖與人物家族樹補丁、各地區增補、模型、預覽圖。12 個 ZIP 合計 2,020 個檔案項目，含 470 個 GLB。重疊版本也原樣保存。

完整下載本目錄，使用 Python 3.9 以上在此執行 `python restore.py`。程式將 26 份資料按 manifest.json 還原到 restored，核對每一卷及完整檔案大小和 SHA-256，再檢查 ZIP CRC。已存在的相同原件會核對，遇到不同內容便停止。分卷是純位元組切片，請勿單獨解壓。使用 Git 請保留二進位檔及換行格式。

### 來源及使用範圍

專案擁有者提供並指定公開的 Claude 遊戲交付。各包原有授權、署名、研究用途及其他限制繼續適用。此目錄未對第三方內容另行授權。請先查閱 v1.3 包內 docs/map/DATA_LICENSES.md、docs/CREDITS.md、各區 README 和字型授權。原包註記部分來源的再散布條件尚待釐清，包含漢典底本、Baxter & Sagart 上古音與 HYDE 資料。請勿假定可商用或將其統一重授權。

氣候含 CRU CL 2.0（New, Lister, Hulme & Makin, 2002，非商業研究與教育用途，其他用途請洽權利方）、GPCP、Temperature 12k、PAGES 2k、HadCRUT5。地形與海岸採 Natural Earth、NASA Blue Marble、NOAA ETOPO1（Fatiando a Terra 整理，CC BY 4.0），另含 PB2002（Bird, 2003）、WikiHan、開元小篆、HYDE 3.2（Klein Goldewijk 等，2017）。其他來源、加工說明和授權全文保留在原包中。歷史、疆界與人物均為遊戲呈現。

同名檔案多有差異，請勿把所有補丁依序覆寫。這是原始快照，整合版另附啟動方式。M1 正式准入狀態不變。
