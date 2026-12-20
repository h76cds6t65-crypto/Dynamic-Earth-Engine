# I73 後續工作｜有限海域與動態海岸

2026-12-21。M1 **NOT_ADMITTED**。已回讀 [dev/m1-i73 實作與實測](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/329e2c72fb25c4172e1464d053f8e9e81e3d62ad)，提交 `329e2c72fb25c4172e1464d053f8e9e81e3d62ad`。

1. 接續前核實私人索引、實際版本 Release 和 Dots 報告。先前均勻與預排世界已驗證，不重傳。新 Front 清冊依賴 I33、I62、I65，工具提交 `4a73f414bfe2afcb626ca1986d40b9eae68f06ef`。分庫驗封存、對帳和原點全量重播。以可信清冊和該庫的 writer 摘要為準，不授權未封存前綴。恢復時將原件留在私人處，公開發布另按現行授權與政策核對。
2. 下一輪先重用 I71 的有限海域支付及既有指定水位升降試驗，核對各格物理支撐與流入、流出和邊界物質帳。以實際有限水量與海盆容量推算水位，驗證回流及混合、連通與斷開、地表與孔隙水、泥沙與碳雙向守恆。指定水位、200 m³ 庫存與自由海面三項分開報告。改變模型須遵照起點及批准制度。
3. 現場選區依固定海陸面觸發，延長 f4 演化時間無法讓現有選區與接縫相交。先用 `make front-support` 判斷原設定，對新動態海岸按其實際時變支撐重新驗證。不要為湊覆蓋搬動接縫或強制粗化。任何限額、同步、CFL、守恆或重播失敗須拒絕整批並保留故障。要延伸同模型資料時以 `make front-extend` 在全新副本接續，不能拼接另一種控制器。當前 f4 不是整秒結果。
4. 在實際待准入配置完成三解析度共同起點與原始完整一秒，重新驗 10%、嚴格縮差、守恆、非負、有限支付、動量與能量。原始 50 ng 問題未解決。另逐項核對 E002–006、E013–018、M0、LC07、面積、球面拓撲、座標、視角與鏡頭獨立、恢復、外部重播和必要的獨立物理驗證。全數通過後始依批准制度提請放行。
5. 保留 30/25/20/10/10/5 與三輪防停滯。發行前 `make verify-license` 並逐件核實外部權利與 [MITNC 生效紀錄](docs/LICENSE_MIGRATION.md)。離線、選配服務與地形交換已列規劃。Robotic 主分支只剩移除說明，不加入依賴，不改防火牆。人體求解仍屬《自成之境》。

[選區與時間細分報告](docs/history/I73-FRONT.md) · [逐項數據](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/329e2c72fb25c4172e1464d053f8e9e81e3d62ad/integration/i73/amr/front_results.json) · [離線操作](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/blob/329e2c72fb25c4172e1464d053f8e9e81e3d62ad/integration/i73/amr/FRONT.md) · [部署、網路與地形接口](docs/DEPLOYMENT_AND_TERRAIN.md) · [統一政策](docs/UNIFIED_ENGINE_POLICY.md) · [上次交接](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/cdc4f3f3787cff464492068dc81985369001b28e)。
