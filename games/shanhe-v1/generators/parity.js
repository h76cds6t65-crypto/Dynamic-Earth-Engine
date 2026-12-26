const R = require(process.argv[2]), fs = require('fs'), I = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(I.map(([f, ...a]) => R[f](...a))));
