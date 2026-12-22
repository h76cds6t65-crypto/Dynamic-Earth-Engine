# I73 Sea｜四庫完成一秒，另兩庫保留完整中斷前綴

2026-12-22，M1 **NOT_ADMITTED**。已讀回 [dev/m1-i73 實作與數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/1c1cd50ee3a2d843c0accfb6b50623691aadb3ca)，程式提交 `1c1cd50ee3a2d843c0accfb6b50623691aadb3ca`。舊指定水位均勻格的一秒泥沙 6.044779016883456% 與嚴格縮差僅適用原配置。

| 有限庫存自由面試驗 | 已存 | 原點重播 | 證據與限制 |
|---|---:|---|---|
| C1、C2 瞬時均混 | 各 1,000 ms | PASS | 回流 FAIL，停止延伸 |
| L1、L2 局部自由面 | 各 1,000 ms | PASS | 連通面積 3 → 22 m²。L2 第 46 面在 397、423 ms 有水、懸沙及碳反向支付 |
| L4 細格 | 672 ms | PENDING | 673 列，存檔、事件鏈和收支已核實 |
| A1 自適應 Fan8 | 816 ms | PENDING | 835 列，18 次重映射，3,176 個跨區粗細非零水流時段，粗化尚未發生 |

各庫到已保存端點的地表與孔隙水、固體、碳和兩軸含衝量動量殘差均為 0。已取回整批保存檔，兩次實際還原通過。L4、A1 只有儲存鏈和帳本核對。新批 Dots 私人上傳、讀回與獨立環境重播 PENDING。獨立物理解 NOT_RUN。舊均勻格、預排 Fan8、Front 已由 Dots 在獨立環境重播已存範圍，不重傳。舊 Front 細格只有 128 ms，固定選區跨區覆蓋 FAIL 保留。

先核對 BACKUP_INDEX、指定 Release、Dots 結果和工作區既有證據。整批包含 21 個 ZIP、JSON 清冊與 Dots.md，另有離線核對頁。核實 I33、I62、I65，其他覆蓋層隨 runtime。以外部可信清冊摘要及工具提交 `5d91c5e7d15caa66d915a619ae82fc1797a950cf` 還原。各世界自足，不依賴舊世界增量。缺件只補失敗項目，原有完整四庫不重跑。

以 CURRENT、LATEST 的 sea 欄及 WORK_IN_PROGRESS 為現行路線。凍結版本以實際提交和驗證證據為準。資料恢復後再看公開開發分支新增的唯讀逐格收支工具。新工具不修改舊封存。

[海盆與收支報告](docs/history/I73-SEA.md) · [實測資料](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/1c1cd50ee3a2d843c0accfb6b50623691aadb3ca/integration/i73/sea_results.json) · [封存工具與操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/5d91c5e7d15caa66d915a619ae82fc1797a950cf/integration/i73/SEA.md) · [上一份交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/2c0d34eea710023deb2602d1d0569c92be5aa572) · [Front 歷史](docs/history/I73-FRONT.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md)

[上次完整 Front 交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/d853dd61fc518c29a22bbce3c41285abc19e00a7) · [預排 AMR](docs/history/I73-AMR.md) · [均勻格](docs/history/I73.md) · [歷史索引](docs/history/pre-I73/) · [部署和地形接口](docs/DEPLOYMENT_AND_TERRAIN.md)。

適格原創部分採 [MITNC-1.0](LICENSE)，自訂代碼 `LicenseRef-MITNC-1.0`。[授權紀錄](docs/LICENSE_MIGRATION.md)與[第三方清冊](THIRD_PARTY_NOTICES.md)繼續有效。保留 v0.11、三輪防停滯、30/25/20/10/10/5、原始驗收與批准制度。本提示詞仍然有效，可以繼續使用。
