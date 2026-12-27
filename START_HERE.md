# I73 Sea｜海域連通、粗化與電腦版兩村一河

2026-12-27 · **NOT_ADMITTED** · [完整進度](CURRENT.md) · [下一輪](WORK_IN_PROGRESS.md) · [機器可讀交接](LATEST.json) · [公開政策](docs/UNIFIED_ENGINE_POLICY.md)

A1 已核實 20 次仍有水的子格退出海域。原 A1 沒有可安全合併的父格，另用隔離試驗驗過合併後的水、泥沙和碳交換。固定區泥沙差距仍由 81.46 kg 擴大到 104.84 kg。停止重複單步近面修正，下一步查共同核心的能量收支。

## 接續提示詞

> 大肥龍，繼續 Dynamic-Earth-Engine 和電腦版《山河與人》。先依擁有者提供的私人索引，在同一提交讀完完整提示詞、所有章節及最終執行指令。核對版本、日期、大小、SHA-256、章序和末行。缺件或不符就明示「全文未核實」，先做能獨立核實的工作。讀取 handoff 的 START_HERE.md、LATEST.json、WORK_IN_PROGRESS.md、CURRENT.md 及 docs/UNIFIED_ENGINE_POLICY.md。核對實際分支、提交、預設及補充備份索引、Release、清冊、Dots 實測、Library 和工作區，按已驗證的最新安全點接續。M1 第一優先，每個實作輪也排入一項遊戲適配。保留 v0.11、原始物理驗收、授權、三輪防停滯、資產保護及批准制度。完成實作、測試、保存、指定分支上傳、讀回與交接。

現行完整稿為 2026-12-26 整合第五版，共 21 章，第 11–14 章處理遊戲，第 21 章負責指引自查。公開政策是摘要。遊戲暫定電腦版，手機暫緩。調度見[第 7 節](docs/UNIFIED_ENGINE_POLICY.md#7-最新浮動權重)，授權、部署及遊戲見同一文件第 14–16 節。

## 從哪裡繼續

- [引擎 58cd1d4c](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/58cd1d4cb02ab18dac73bafadf4c40919918382a) 的[一秒結果](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_ONE_SECOND.md)、[近面重建](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_NEARFACE.md)、[供體濃度](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_DONOR.md)、[安全粗化](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_RELEASE.md)與[海域斷開](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/58cd1d4cb02ab18dac73bafadf4c40919918382a/integration/i73/SEA_DISCONNECT.md)均保留重現方法。L4、A1 的一秒增量已讀回及本機還原。原 Dots 重播只覆蓋 L4 672 ms、A1 816 ms，新增區段待異環境重播。
- [遊戲 a27b3f6d](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1) 可下載[電腦版 ZIP](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/archive/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501.zip)。完整解壓後到 games/shanhe-v1/page。開啟 [human.html](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/page/human.html) 玩《河谷一年》，或開啟 [villages.html](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/page/villages.html) 在第 19 旬切換洪水，比較兩村和沈家的存糧。保留同目錄的 villages-data.js。[兩村一河](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/audit/VILLAGES.md)使用合成歷史。[river.html](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/page/river.html) 預設合成水情，另支援[獲准的唯讀觀測](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/a27b3f6d6172cc3ed1f7e23a8b4dc04f2c51c501/games/shanhe-v1/audit/RIVER.md)。完整地圖與實際世界資料均未隨附。
- [前一份交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/14f6539213437ecc38a4f2bf47ece83566216c76)、[Sea 基線](docs/history/I73-SEA.md)、[Front 歷史](docs/history/I73-FRONT.md)、[預排 AMR](docs/history/I73-AMR.md)、[原均勻格](docs/history/I73.md)、[更早歷史](docs/history/pre-I73/)及[部署與地形接口](docs/DEPLOYMENT_AND_TERRAIN.md)保留原有適用範圍。

適用原創部分使用 [MITNC-1.0](LICENSE)。保留[授權紀錄](docs/LICENSE_MIGRATION.md)及[第三方清冊](THIRD_PARTY_NOTICES.md)。本提示詞仍然有效，可以繼續使用。
