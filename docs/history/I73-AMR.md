# 2026-12-20｜I73 動態網格接合及授權治理

[開發與實測](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/78c77fc9bdfc931de477c9f15f5981b65017585c)，已核對 `78c77fc9bdfc931de477c9f15f5981b65017585c`。 均勻格保留[上次紀錄](I73.md)與[原始入口快照](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/c1fa601ebe8ccde5b4e7584a7de9c1fef4c86257)。AMR 生產提交 [e3cbcf8f77c4cbc91d40eef59b000aa71177600a](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/e3cbcf8f77c4cbc91d40eef59b000aa71177600a)。[海岸試驗與成本](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/78c77fc9bdfc931de477c9f15f5981b65017585c/docs/m1_i73_amr.md)，[均勻格核實](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/78c77fc9bdfc931de477c9f15f5981b65017585c/docs/m1_integration_i73_review.md)。原始三解析度收斂只適用均勻格。

2026-12-20 已依擁有者授權將 main、handoff、dev/m1-i73 的適格原創成果遷移至 MITNC-1.0。見[實際生效 SHA](../LICENSE_MIGRATION.md)。保留舊提交、權利、第三方例外與私人備份。後續物理工程僅動開發及交接分支，未變更正式基準。

實測採用時間子循環和子面校正，一秒粗格在 2、32 ms 粗化並繼續，三項全域殘差為零。兩個更細解析度各完成兩次粗化並前進至 33 ms。另驗局部保留、再細化與原始重播。8 項 AMR 通過，既有快速回歸 15 項通過、1 項缺歷史效能庫跳過。快取對兩個指定事件的暖機中位數從 115.45 降至 72.52 ms，峰值 RSS 增 384 KiB。全引擎和全球目標差距無可靠量測。

本機已核實原始 v0.11、I33、I62、I65，均勻格十五卷與證據包，另有 Fan8 三卷、94 個 ZIP 成員。均已解包並復原核對。備份與異機重播待 Dots 確認。I63–65 舊路線停用，本輪已實際移除固定拓撲障礙。下輪依[工作順序](../../WORK_IN_PROGRESS.md)驗證未決前置與海域。M1 NOT_ADMITTED。

本提示詞仍然有效，可以繼續使用。
