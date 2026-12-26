# 原型重現方式

以 [v1 首次公開提交](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/ae87b747f70784c3163d6d3c798a41d0ff1bc172) 為基線。這份審查只增加測試、結果和文件。執行時請在遊戲目錄 `games/shanhe-v1`，使用 Linux、Python 3.12 及 Node.js 24。核對 [results.json](results.json) 和[整合審查](../REVIEW.md)。各組有重疊，不能相加當作互相獨立的案例。

## 公開副本

```sh
sha256sum -c SHA256SUMS.txt --quiet
python3 -B -c "from tools.build_web import build, B; assert build().encode() == (B / 'page/human.html').read_bytes()"
node audit/check_standalone.mjs
while read -r test; do python3 -B -m unittest "$test" || exit 1; done < audit/public_tests.txt
```

[公開測試清單](public_tests.txt) 列出 25 個模組。執行單一模組的結果可直接比對。這次在各自的臨時副本中執行，每個模組另起一個行程。公開分支不含地圖輸入資料，直接使用全目錄探索會遇到缺件。文字包測試的原路徑為 `tests/../../packs`，因此即使完整原包也會跳過一次。

```sh
node audit/probe_saves.mjs
node --test audit/test_live_storage.mjs
```

[原型審查提交](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/commit/6ce4816a99707d644c769f24f811b7bf55cdbc38)中的第一個命令會回傳 1。修正後兩個命令均應成功。保留原檢查程式，另測資料版本、舊檔、存滿、重開、損壞與不同視窗先後寫入。見[存檔檢查](STORAGE.md)。初版的 results.json 保留當時的結果。

## 舊引擎與 I73

在其他目錄準備兩份公開原始碼。M0 指向 [M0R265 的根目錄](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/6d31221bfcb2c6d7d4821d5522d15a5c3212c1c0)，I73 指向 [I73 的根目錄](https://github.com/h76cds6t65-crypto/Dynamic-Earth-Engine/tree/5dded5572f0ed036bef13e3819591454ab6727f2)。路徑使用絕對路徑。兩者不相互覆蓋。腳本的版本欄是本次對照的預期值，重跑前請自行核實來源版本。

```sh
PYTHONPATH="$PWD:$M0" python3 -B -m unittest tests.test_map_frame_export
python3 -B audit/engine_probe.py "$M0" --sea "$I73/integration/i73/sea_results.json"
```

測試會在臨時目錄建立合成世界，核對提交版本、重開、完整狀態摘要、展示副本及時間選取。I73 僅檢查公開摘要的欄位和數量，沒有載入私人世界或重跑求解器。測試用 JavaScript 時間選取函式獨立於遊戲畫面。

## 需要完整交付包的測試

GAME 指向已核實的 `DEE_山河與人` 完整副本。只在本機執行，勿把原包、生成資料或本機路徑提交到公開分支。重算與測試輸出放在暫存區。完整測試需要 Pillow，舊引擎測試需要上節的 M0。請先核實來源，腳本會執行該版本的程式。

```sh
python3 -B audit/verify_full.py "$GAME"
python3 -B audit/probe_play.py "$GAME"
TMP_RUN="$(mktemp -d)"
(
  cd "$GAME" || exit 1
  export PYTHONDONTWRITEBYTECODE=1
  for test in tests/test_*.py; do
    name="${test##*/}"
    PYTHONPATH="$GAME:$M0" python3 -m unittest "tests.${name%.py}" || exit 1
  done
  bash port/mk.sh "$TMP_RUN/modules.js" &&
  node port/chain.mjs "$TMP_RUN/modules.js" page all - "$TMP_RUN/out"
)
python3 -B audit/verify_full.py "$GAME" --generated "$TMP_RUN/out"
```

交付包的 33 個模組先獨立測，再加上指定舊引擎的 6 項匯出測試。只比較解析後的 14 份 JSON 資料，沒有重製外部原始地圖、圖磚或字型。遊戲的局部平衡、畫面流暢度、手機與正式多人權限不在這些腳本的通過範圍。
