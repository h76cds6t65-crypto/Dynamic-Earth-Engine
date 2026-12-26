# 用了誰的東西

| 項目 | 來源 | 授權 | 用在哪裡 |
|---|---|---|---|
| 人體底模、變形目標（含嬰兒與孕期）、骨架與權重 | MakeHuman 社群，`makehumancommunity/makehuman` 倉庫的 `makehuman/data` | CC0 1.0（公眾領域貢獻） | 經 `tools/build_body.py` 取出需要的部分，壓成 `web/body.bin` |
| three.js 0.188.0 | three.js authors | MIT | 3D 繪圖，打包在 `web/body3d.min.js` |
| fflate 0.8.4 | Arjun Barrett | MIT | 解壓縮 `body.bin`，打包在 `web/body3d.min.js` |
| esbuild 0.28.2 | Evan Wallace | MIT | 只在打包時使用，不在成品裡 |
| 霞鶩文楷 TC、Noto Sans TC | Google Fonts | SIL OFL 1.1 | 由網路載入，沒有放進檔案 |

沒有使用 MakeHuman 的程式碼。頭髮、衣服、皮膚上色、眼睛、表情組合、姿勢、舞台、河谷地形與房子都是為這個專案寫的程式。
2026-12-22 讀過該倉庫的 `LICENSE.md` 與 `LICENSE.ASSETS.md`：資料部分是 CC0 1.0，程式碼部分是 AGPL。這裡只用了資料。

## MIT 授權條款（three.js、fflate）

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

- three.js：Copyright © 2010-2026 three.js authors
- fflate：Copyright (c) 2026 Arjun Barrett
