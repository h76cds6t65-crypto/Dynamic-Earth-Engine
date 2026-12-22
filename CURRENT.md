## I73 Sea 尚未封存全組，先核對中斷保存點

2026-12-22。M1 **NOT_ADMITTED**。已回讀 [自由水面、重播與試算](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/af59fef5b2d06fa985461874d9db4f3f74fc5a37/integration/i73)。已核對舊 Front 三庫 Dots 獨立環境同模型重播，包括細格僅 128 ms 的已存部分。原跨區覆蓋 FAIL 仍在。舊三組不用重傳。

在原生起點獨立驗證有限庫存。瞬時均混粗、中格各 1 s 及重播已完成，缺少實際回流，停止。局部自由面粗、中格各 1 s 及重播已完成，水含孔隙、固體、碳、兩軸含衝量動量殘差為 0。中格在 397 與 423 ms 於同一面出現三項反向支付。封存 C1、C2、L1、L2 已核對分卷，整組尚待收齊。局部細格和局部 Fan8 粗格上次分別印出 672 和 816 ms 交易，先查新證據。未完成的進度列不能當封存。

先檢查工作區 sea_work/resolved 與 sea_work/tide 的 sealed.log、sealed.sha、sealed.json、audit 及 sealed4、sealed1 的 writer，核對當前程序。檢查 out 與 delivery 的新封存和 Library 收據。勿重跑已驗證的四庫，勿重啟進行中工作。依 [恢復程序](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/af59fef5b2d06fa985461874d9db4f3f74fc5a37/integration/i73/SEA.md) 在副本核實。新批 Dots PENDING。舊 I33、I62、I65 仍須驗證，其他覆蓋層按新清冊。三格原生開局另發現活動層粗格比細格多 250 ng，底層差額相反，另有水量 50 ng。試算通過不改起點，不核准容差。整合連續停滯 0 輪。

[上次完整交接與原有效規則](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/d853dd61fc518c29a22bbce3c41285abc19e00a7)。舊交接中 Front 等待外部重播的敘述已更新。

## 上輪原文存查

# I73｜現場選區已在粗、中格完成一秒演化與重播

2026-12-21。M1 **NOT_ADMITTED**。已回讀 [dev/m1-i73 實作與實測](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/329e2c72fb25c4172e1464d053f8e9e81e3d62ad)，提交 `329e2c72fb25c4172e1464d053f8e9e81e3d62ad`。

| 獨立世界 | 已核實 | 限制 |
|---|---|---|
| 均勻格 | 三格各 1 s，泥沙差距 6.044779016883456%，嚴格縮小，串行及 189 段各 3,000 步 | 只適用於原均勻格。粗格初始孔隙水逐格投影多 50 ng，容差未批准 |
| 預排 Fan8 | 粗格 1 s，25 → 46 → 39 → 32 格，1,004 列完整重播 | 只驗證預排區域。中細格各 33 ms 接口試驗 |
| Front 粗格 | 25 → 60 → 46 → 60，1 s，4,040 個跨區粗細非零水流時段 | 中斷前完整重播。重建後整庫雜湊和末事件吻合，再驗全帳 |
| Front 中格 | 100 → 191 → 149 → 177 → 184 → 191，1 s，7,996 個跨區粗細非零水流時段 | 無快取逐事件重播通過 |
| Front 細格 | 原控制器 119.5 ms 超過 CFL 上限。新控制器從原點獨立起跑，9 次拒絕後二分，128 ms、274 微步重播通過 | 固定海陸選區無法碰到分區接縫，跨區粗細水流覆蓋 FAIL。獨立接縫對照不代替原結果 |

Front 三庫水、固體、碳末端守恆殘差為 0。指定海面。粗化、再細化、通量替換、恢復與故障注入均有實測。實際候選三格一秒收斂 NOT_RUN。舊短窗方向三輪停止，目前整合連續停滯 0 輪，固定標記下的覆蓋方法因不可達直接停止。

## 恢復與驗證

均勻格十五卷加證據與預排 Fan8 三卷，兩組 Dots 遠端讀回、恢復、獨立環境同模型完整重播 PASS。新 Front 三庫完整快照分別 4、10、3 卷，另附 runtime、外部 JSON 清冊與 Dots 指令。沿用原始 I33、I62、I65，無舊世界增量依賴。本機合併、CRC、精確成員、逐檔摘要、全量恢復、SQLite、末事件及重新對帳 PASS，重現原覆蓋 FAIL。Front 私人上傳與獨立重播 PENDING。獨立求解器 NOT_RUN。

下一步以有限庫存、自由水位、雙向混合和動態連通解除固定海岸限制。保留原始三格、動量能量、完整前置、獨立驗證及批准。網路研究和居民接口均為選配規劃，Robotic 上游已移除工具，暫停採用。原創適格部分沿用 [MITNC-1.0](LICENSE)，[例外](THIRD_PARTY_NOTICES.md)與歷史權利不變。

[選區與時間細分報告](docs/history/I73-FRONT.md) · [逐項數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/329e2c72fb25c4172e1464d053f8e9e81e3d62ad/integration/i73/amr/front_results.json) · [離線操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/329e2c72fb25c4172e1464d053f8e9e81e3d62ad/integration/i73/amr/FRONT.md) · [部署、網路與地形接口](docs/DEPLOYMENT_AND_TERRAIN.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md) · [上次交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/cdc4f3f3787cff464492068dc81985369001b28e)。
