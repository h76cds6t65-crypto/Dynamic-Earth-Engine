# I73｜粗格動態網格一秒重播通過，M1 未准入

2026-12-20。[開發與實測](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/78c77fc9bdfc931de477c9f15f5981b65017585c)，已核對 `78c77fc9bdfc931de477c9f15f5981b65017585c`。

| 配置 | 本機可核實結果 | 尚未完成 |
|---|---|---|
| I73 均勻格 | 25、100、400 格各 1 秒。泥沙差距 6.044779016883456%，相鄰差嚴格縮小。串行與 189 段各 3,000 步已完整重播。 | 粗格初始水較中、細格各多 50 ng，已確認是孔隙水逐格取整，未批准容差。 |
| I73 Fan8 海岸 | 25 → 46 → 39 → 32 格。1,004 列、2,000 微步全量重播與 16,248 筆粗細子面時段對帳通過。水、固體、碳全域殘差為 0。 | 指定水位且預排區域，中格與細格僅 33 ms 接口檢查。AMR 三解析度收斂 NOT_RUN。 |
| 局部粗化選擇 | 另測三區接受兩處，無損條件不符保留一處。再度細化、共同演化並重播至 3 ms。 | 尚未整合為依物理場自動細化的正式世界。 |

I73 均勻格十五卷與新 AMR 三卷分開保存。本機重組、成員、CRC、雜湊、實際復原與帳本核對 PASS。重播需要 I33、I62、I65 原始輸入，兩組世界互無事件依賴。私人索引可核到 I72 中格，I73 兩組 Dots 恢復與重播 PENDING。獨立物理 NOT_RUN。舊短窗三輪路線已停止，目前整合連續停滯 0 輪。

下一步接合物理條件驅動的細化、選擇性粗化、細格 CFL 與有限海域自由水位、混合回流。保留 E002–006、E013–018、M0、LC07 等正式前置。M1 **NOT_ADMITTED**。

2026-12-20 起可授權原創成果採 `LicenseRef-MITNC-1.0`。保留第三方與歷史授權。舊封存不得覆蓋新授權，舊有正式物理基準及備份不動。[LICENSE](LICENSE) · [授權紀錄](docs/LICENSE_MIGRATION.md) · [第三方清冊](THIRD_PARTY_NOTICES.md) · [統一工程政策](docs/UNIFIED_ENGINE_POLICY.md)。

[海岸試驗與成本](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/78c77fc9bdfc931de477c9f15f5981b65017585c/docs/m1_i73_amr.md) · [均勻格核實](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/78c77fc9bdfc931de477c9f15f5981b65017585c/docs/m1_integration_i73_review.md) · [工程紀錄](docs/history/I73-AMR.md) · [後續工作](WORK_IN_PROGRESS.md) · [狀態](LATEST.json)。
