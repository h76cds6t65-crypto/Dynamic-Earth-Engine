# MITNC-1.0 授權遷移紀錄 · Licensing decision

2026-12-20（臺灣時間）。此決策補上 v0.11 第 04 節尚待選擇的軟體授權。保留原規格、資料分權、科學前置、歷史證據、備份及批准制度。正式文本為根目錄 [LICENSE](../LICENSE)。

## 適用範圍 · Scope

自各分支首次加入本授權的提交起，專案權利人對有權授權的原創程式、文件、數值模型、研究、測試工具、基準、設定及其餘適格成果採用 MIT + NO CLAUDE License (MITNC-1.0)。識別為 `LicenseRef-MITNC-1.0`。未來新增的適格原創內容沿用此授權。僅在已確定適用的範圍內授權，檔案所在目錄、作者帳號、合併或備份均不證明權利歸屬。

Existing lawful grants remain intact. Third-party materials and contributions lacking relicensing authority are outside this grant. Keep their original terms, notices and attribution. Never replace an existing third-party header. See [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). Archived snapshots retain their historical status. This decision neither revises evidence nor asserts permission to publish private assets.

## 官方版本與核對

- [The Shop 官方來源](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/LICENSE)與[使用說明](https://github.com/the-shop/mitnc/blob/c60939f0d38bcd3368c16680de33d2cf96adb87a/README.md)，提交 `c60939f0d38bcd3368c16680de33d2cf96adb87a`。官方 LICENSE 的 SHA-256 為 `2090f6c6012b88de074e5c60de0a0fcd54bccae4b6250be747ebe0e90c9dfb71`。
- 依官方說明，著作權行使用 2026 年及公開專案擁有者帳號 `h76cds6t65-crypto`。未推定個人法定姓名。其餘位元組完全相同。專案 LICENSE 的 SHA-256 為 `10b5cba066053746469394d0ccc3bf7497334dd1963dde1a70d914773062fb08`。
- 本次核對三個分支的 245 個不同檔案內容、各分支 README 與 LICENSE 路徑歷史及倉庫公開 Release。原先均無根 LICENSE，main 的簡介曾以 Open-source 描述初衷。未發現指定套件授權的設定檔、既有授權徽章或公開 Release。這項檢查未涵蓋所有舊分支、離線授權、外部合約或個別貢獻者權利鏈。
- MITNC 屬 source-available。因[開放原始碼定義第 5 項](https://opensource.org/osd)的限制，發布資料應避免單獨使用「MIT」「OSI 開源」等標籤。託管平台的 Other 或 NOASSERTION 只反映自動識別。
- 現行範圍限 main、handoff 及 dev/m1-i73。其他分支日後整合時先核對來源及權利。原始封存、歷史提交與事件鏈保持原樣。私人備份繼續依原本權限管理。

## 工具、模型及長期合作

以下為專案操作流程，不另設授權條件。所有定義、例外、範圍及補救依 LICENSE 第 1 至 3 條原文。

1. 原創成果的副本或重要部分須保留要求的聲明。再散布、轉授權及衍生作品（包括衍生資料集、權重及基準）須遵守第 2 條的下游要求。不得向排除對象轉授權、轉交、出售或明知而提供受涵蓋成果。公開託管本身受第 2(c) 條保障。
2. 依第 2(a) 條核對主體、控制關係、代表身分及實際受益人。Claude、Claude Code、Opus 與代理平台依實際營運和用途判斷。不得簡化成禁止一切獨立使用者選用某個工具。第 2(c) 條保留獨立第三方為自身非 Anthropic 目的選用工具的自由，並未賦予 Anthropic 或關係企業留存、訓練、評測、蒸餾或其他使用權利。
3. 團隊預設改用本機測試、直接程式審查或權利相容的服務。使用代管平台前檢查實際模型路由、受益方、服務條款、留存、回饋、訓練與評測。僅關閉訓練不足以判斷其他用途。無法核實時先用獨立撰寫、未含本案材料的抽象問題，停用自動整庫匯入與回傳。私人檔案及 Dots 備份不得移交未獲授權的第三方。參考[商用資料用途](https://privacy.anthropic.com/en/articles/7996868-is-my-data-used-for-model-training)及[留存](https://privacy.anthropic.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data)。
4. 不對歷史工具使用作追溯判定。公開 GitHub 中的 LICENSE 不會技術性阻擋爬蟲。對未來自有站點可另行決定是否啟用爬蟲控制。未更改主機、第三方帳戶或已授予的權利。

## 發布及恢復

- 從歷史封存還原時保留原件，在新的發布副本套用生效紀錄及權利清冊。對照 LICENSE 全檔雜湊、README 及 SPDX，檢查原始檔、發行包及適用第三方通知。舊檔不得反向覆蓋現行政策。
- 如新增 Python PEP 639 套件，使用 `LicenseRef-MITNC-1.0` 並納入 LICENSE。npm 使用 `SEE LICENSE IN LICENSE`，Cargo 使用 `license-file = "LICENSE"` 且避免重複宣告 license。混合授權交付物另作元件及成員審查。
- 每次發布先核對來源、原始授權、署名、第三方相容性和散布方式，再做物理與恢復驗收。保留成熟技術重用及原訂 30/25/20/10/10/5 調度。任何新授權、權利爭議或相容性例外另行審核。此文件為工程紀錄，不保證特定司法管轄區的法律效果。

## 生效提交 · Effective commits

下表所列提交在各分支首次加入 LICENSE。後續登記及讀回提交不更改生效點。下游應核對實際取得的分支、提交及隨附檔案。

| 分支 | 遷移前提交 | 生效提交 |
|---|---|---|
| `main` | [6c417cfa1434d75113e2ef7bfce7df3491c68b35](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6c417cfa1434d75113e2ef7bfce7df3491c68b35) | [f90de7759c89256e5b894879d56151f5a7bf962b](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/f90de7759c89256e5b894879d56151f5a7bf962b) |
| `handoff` | [c1fa601ebe8ccde5b4e7584a7de9c1fef4c86257](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/c1fa601ebe8ccde5b4e7584a7de9c1fef4c86257) | [28554adb8efe7a9dafdc5c6ee3d0a237ffcc4925](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/28554adb8efe7a9dafdc5c6ee3d0a237ffcc4925) |
| `dev/m1-i73` | [e3cbcf8f77c4cbc91d40eef59b000aa71177600a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/e3cbcf8f77c4cbc91d40eef59b000aa71177600a) | [24ef9579126b90ef8684fd8a5964533b5591008e](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/24ef9579126b90ef8684fd8a5964533b5591008e) |

三個分支的 LICENSE 內容完全一致，Git blob 為 `b65cd8725fd864a4b707d4a45eee749de4462b15`。已依原父提交檢查變更集合。未改寫任何歷史提交或正式基準。後續工具與整合進度見 [handoff](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/handoff)。
