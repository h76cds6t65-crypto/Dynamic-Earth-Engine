// 給 node 用：載入社會結構的核心與資料
const fs = require('fs'), V = require('../web/core.js'), P = require('../web/polity_core.js'); P.init(JSON.parse(fs.readFileSync(__dirname + '/../content/polity/polity.json'))); module.exports = { V, P };
