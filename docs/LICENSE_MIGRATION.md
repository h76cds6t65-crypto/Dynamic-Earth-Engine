# MITNC-1.1 授權遷移紀錄

2027-01-01（臺灣時間）。本次依專案擁有者指示更新 [LICENSE](../LICENSE)。自各分支首次採用本版的提交起，專案自有或已取得改授權同意的原創成果，預設採 MIT + No Capture License（`LicenseRef-MITNC-1.1`）。本次對 main 的授權僅及於這次授權文件更新。

## 哪些內容適用

- 程式、研究、文件、數值模型、基準、測試及設定依實際權利逐件判斷。適用範圍限權利人自有，或已取得全體相關貢獻者書面同意的內容。未釐清權利的部分不納入。提交者帳號、使用的工具與公開託管位置都不能證明權利歸屬。
- 已依 1.0 發出的副本維持原授權。參閱[原專案全文](../LICENSES/LicenseRef-MITNC-1.0.txt)、[首次遷移及生效紀錄](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/69239abe85072eb3b932bf06e6e274f3456588e0/docs/LICENSE_MIGRATION.md)與[第三方清冊](../THIRD_PARTY_NOTICES.md)。不撤銷既有合法授權，也不改動封存、先前版本或私人資產的公開權限。
- 《山河與人》原始交付包、外部模型、地圖、氣候與語言資料、字型和函式庫的權利分開核對。沿用[遊戲來源與限制](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/dev/shanhe-v1/games/shanhe-v1/DISTRIBUTION.md)。不覆寫第三方條款、舊版規格或歷史實驗紀錄。
- 引擎的 `integration/i73/amr/restore_front.py` 與 `restore_sea.py` 保留 1.0。兩者與 `restore_amr.py` 共同受既有 Sea 清冊逐位元組驗證。復原時用原清冊和原工具，勿調低驗證要求。重現舊實驗或效能基準請取當時提交，例如[更新前的 I73](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/844aabdf4540dedce99f530820bdfcc7547b588e)。

## 版本核對

| 對象 | SHA-256 |
| --- | --- |
| [上游 v1.1 原文](https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/LICENSE) | `0949c23956044756098dd944286457dcaceb2d894a81a5b9e5705468c3a9b35b` |
| 本專案 LICENSE | `456243ea8165e06e29e410651f94ebc67f39d3a7daefaaa6b21becd4493fc603` |
| 本專案 1.0 歷史全文 | `10b5cba066053746469394d0ccc3bf7497334dd1963dde1a70d914773062fb08` |

[上游發布](https://github.com/the-shop/mitnc/releases/tag/v1.1)標籤指向 `8dea197056e82416279401cd7223d6ff8ad0f198`。依[採用說明](https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/README.md)保留原著作權行 `Copyright (c) 2026 h76cds6t65-crypto`，其餘位元組與範本一致。2027 是更新日期。以下列出每個分支的遷移前版本，下一個加入 1.1 的提交為生效點。

| 分支 | 遷移前提交 |
| --- | --- |
| `handoff` | [12ef2dcdaa9bc7bb79ee1ad49bf687c07fdf13ed](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/12ef2dcdaa9bc7bb79ee1ad49bf687c07fdf13ed) |
| `dev/m1-i73` | [844aabdf4540dedce99f530820bdfcc7547b588e](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/844aabdf4540dedce99f530820bdfcc7547b588e) |
| `dev/shanhe-v1` | [6f5df80f2d7892076a909560a18754e43f092b25](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6f5df80f2d7892076a909560a18754e43f092b25) |
| `main` | [69239abe85072eb3b932bf06e6e274f3456588e0](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/69239abe85072eb3b932bf06e6e274f3456588e0) |

## 發布和復原檢查

1. 依第 1 條保留著作權、完整授權、SPDX 及相關署名和權利管理標識。受涵蓋的衍生成果再散布時亦須遵守。取得舊封存後先驗證原檔，再對新發行副本分別檢查。
2. 本版 NC 代表 No Capture。第 2(a) 條按集團控制關係、訓練來源、研究限制及差別供應等實際條件判斷，並須一併查核第 2(b) 條例外。勿沿用舊版的單一公司名單。第 2(c) 條列出排除用途。獨立使用者使用第三方工具前，依第 2(d) 條檢查用途、暫存、留存及再利用。狀態變動、補救與終止見第 2(e) 條。私人資料仍遵守原備份和存取政策。
3. 對外標明自訂 source-available 授權。新增 npm 套件使用 `SEE LICENSE IN LICENSE`，Cargo 使用 `license-file = "LICENSE"`，Python 專案依 PEP 639 標示 `LicenseRef-MITNC-1.1` 並打包 LICENSE。引擎分支執行 `make verify-license`。可用同一份檢查器對其他分支的工作副本執行 `python3 tools/check_license.py /path/to/checkout`。
4. 本次不改原始驗收、正式基準、模型身分、歷史事件、部署或網路存取規則。授權以英文全文為準。第三方相容性、資料權利與實際交付範圍須另行審查。
