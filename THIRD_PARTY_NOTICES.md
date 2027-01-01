# 第三方清冊 · Third-party notices

適用於 Dynamic-Earth-Engine 的公開分支與後續發布審查，2026-12-20。各分支攜帶的檔案不同。這份清冊區分執行依賴、歷史參考及資料來源，並未把整套依賴放入本倉庫。每份交付應另附實際版本與成員表。

**The [root license](LICENSE) covers only original material the project can license.** Third-party components, their own portions of modified files, upstream notices, quoted material, external data and assets retain their original terms. A link, benchmark or mention confers no redistribution rights. Unverified material is excluded from the grant and held from redistribution pending review.

## 執行環境與來源

| 元件或來源 | 接合與適用條款 | 發布處置 |
|---|---|---|
| [CPython 3.13.5](https://docs.python.org/3.13/license.html) 與標準庫 | I73 外部執行環境，PSF License Version 2 及隨附歷史與個別元件條款 | 此處未附直譯器。隨包提供前核對發行版及內含元件通知。 |
| [Node.js 22.16.0](https://github.com/nodejs/node/blob/v22.16.0/LICENSE) | 外部工作程序，Node.js contributors 的 MIT 條款及所含其他元件的各自條款 | 保留 Node 整份 LICENSE 及相關通知，不把執行環境列為專案原創。 |
| [SQLite 3.46.1](https://www.sqlite.org/copyright.html) | Python sqlite3 使用 SQLite 核心，作者聲明將核心置於公有領域 | 此聲明不改變 Python 封裝、擴充模組或資料庫內容的權利。 |
| [Zstandard 1.5.7](https://github.com/meta/zstd/tree/v1.5.7) | I72/I73 分頁及檢查點工具動態使用系統 libzstd。上游提供 [BSD](https://github.com/meta/zstd/blob/v1.5.7/LICENSE) 或 [GPLv2](https://github.com/meta/zstd/blob/v1.5.7/COPYING) 路徑 | 不附二進位。打包前按實際選用版本和路徑完整履約，另核對發行版所含檔案。 |
| [GNU Make](https://www.gnu.org/software/make/) | 外部建置工具，未隨案散布 | 執行工具和複製工具程式碼分開記錄。 |

## 物理解法、地理資料與研究

- I27 歷史參考使用 [Clawpack 5.14.0](https://github.com/clawpack/clawpack/blob/v5.14.0/LICENSE) 與 [Riemann](https://github.com/clawpack/riemann/blob/v5.14.0/LICENSE)，BSD-3-Clause，Copyright (c) 1994-2018, Clawpack Developers. All rights reserved. 兩份上游 LICENSE 的 SHA-256 同為 `668317944192d8217d63c0fd0730f889bd07f759b69ed6b657e1fb9902145ebe`。歷史測試使用 [NumPy 2.3.5](https://github.com/numpy/numpy/blob/v2.3.5/LICENSE.txt)。此處保留獨立參考紀錄，未隨本次變更散布其源碼或執行檔。若將來散布，需攜帶相應完整原文、免責、署名與隨附依賴通知。
- 歷史地圖試驗涉及 Basemap-data 2.0.0 的 GSHHG 衍生遮罩、pyogrio 0.12.1 所附 Natural Earth 對照。原始版本與再散布範圍仍需逐項核對。地圖、DEM、邊界、衛星觀測、模型權重及外部媒體不因轉檔、合成或放入封存就轉授權。未核實來源、版本、垂直基準、署名與衍生資料權利前，保留來源指引及允許的摘要。
- GeoClaw、Basilisk、TELEMAC、Delft3D、AMReX、GMP、ANUGA、HEC-RAS 等作為方法或候選的紀錄不代表已取得個別元件的散布許可。論文、引用、圖表、第三方求解器、外部建議與他人提供的地圖或模型保留各自權利。Claude 或 Opus 協助過的內容應依來源、實際條款及權利範圍逐件判定。
- [MITNC-1.1 範本](https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/LICENSE) 來源為 The Shop。2027-01-01 更新時依[官方用法](https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/README.md)填入著作權行。範本來源與本專案原創內容分別記錄。
- [Robotic](https://github.com/LEXUGE/robotic/tree/de5a80dbbee068fcfc524dd39e0ab44c615cfe44) 僅作自架服務的歷史研究。[2026-12-21 回讀的主分支](https://github.com/LEXUGE/robotic/tree/38dbc3c85c2ce903b9b7e3d9694f84fb81101104) 僅剩 Removed 說明，暫停採用。原快照未見明示授權，程式、資料與匯出規則均未納入。外部來源條款另核。Humanoit 未引入，人體與地面環境的交換尚在[接口規劃](docs/DEPLOYMENT_AND_TERRAIN.md)階段。

## 接入與散布決策

1. 新增依賴時登記來源網址、版本與摘要、權利人、原始 LICENSE 與 NOTICE、修改、引用、動態或靜態連結、程序邊界、資料流、實際交付物及審查結論。禁止以專案授權覆蓋第三方標頭。
2. MIT、BSD、Apache-2.0 等逐件保留所需聲明、修改註記與適用 NOTICE。CC 素材核對版本、署名、相同方式分享、商用與改作條件。未釐清的不散布。
3. 對須整體以 [GPLv3](https://www.gnu.org/licenses/gpl-3.0.html#section10) 散布的組合，MITNC 的追加排除可能衝突，不把兩套條款直接疊加。對 [LGPLv3](https://spdx.org/licenses/LGPL-3.0-only.html) 確認連結方式、替換或重新連結、修改除錯、通知及源碼義務。保留外部參考、成熟求解器與可驗證接口，分程序仍須依事實核對。
4. 發布時按實際版本建立依賴清單與素材權利表，附完整必要聲明。任何「未附」只描述本輪公開交付，不認證所有舊分支與私人封存。

[遷移與工具使用規則](docs/LICENSE_MIGRATION.md)
