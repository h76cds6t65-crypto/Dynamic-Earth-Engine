# Cross-series reuse policy / 跨研究系列共同工程原則
2026-12-14 — user explicitly approved: **不同研究系列應當相互提供成果，而不是彼此獨立、重複建造。**
適用所有 M0R、T、GEO、E、R、M1 及未來研究方向。保留原始設計意圖與全部歷史證據。
1. 研究可獨立隔離；通用功能優先發現、引用、測試、適配既有實作。新功能先列來源、固定版本、接口、單位、所有權、時鐘、守恆與驗收範圍。
2. 優先共用同一幾何/拓撲、權威庫存帳本、時間同步、持久提交與可重播接口；候選替代可並存比較，但不可悄悄成為第二權威或雙重扣帳。
3. 發現跨系列需求，建立雙向依賴紀錄；上游改進用相容性測試驗證後再下游採用。失敗、不適用及不同假設明列；不為消除重複而刪除原始資料、獨立對照或可替換模組。
4. 不要求所有相關研究先完成；先做最小守恆閉環、隔離候選、跨接口驗收、再逐步擴充。原正式門檻、M1/Astra 分線及已核實版本不變。
5. 效能需同等輸入、輸出與誤差範圍的實測；不能以省略驗證、精度、物理功能或重播達成。
## Immediate dependencies
R01 consumes T01 geometry, T02 orientation, T03 hydrodynamic receipts, T06 passive sediment, M266 E017 remap/Stock debt, M267 E018 exact subcycling; R02 consumes R01 matched support and existing ACSCS limiter. R03/R05/R10/R18/R21 and T07 are complementary, not prerequisite blanket adoption. GEO04/GEO06 are future topology/layer consumers, not claimed integrated now.
## R01 bridge preregistration
Parent 4f1e0eb9bd2f5b2e72ef10539aacb7f376a690ac; pinned E018 ceb43bf9b61ee63dae30b75c6946132034d8cafd, E017 f3e66bd9dc7d17ed4c0e49cb89f8c908c1070884. Reuse E018 actual log and E017 Stock rather than reimplementing solver/ledger. Read-only audit of signed exact sediment transfers, canonical face identity and owner direction, integer-ng projection plus exact debt (never transfer twice). Check per-cell reconstruction including all faces; exact global closure, mixed windows, reject bad receipt or discontinuity. Same physical baseline twice if original sources recovered. No new physics, true multi-strip AMR, R02 activation or speed claim. Native Git DNS failed; use original archive bytes or pinned source reconstruction, distinguish partial restoration from full M268.
