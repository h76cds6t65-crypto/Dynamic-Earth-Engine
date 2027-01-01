// SPDX-License-Identifier: LicenseRef-MITNC-1.1
// Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
// Read-only diagnostic. Reproduce the opening Manning stress and the native
// single-material erosion request in the same arithmetic order as native_local.
'use strict';
const {material, rows} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const m = material.materials[0], rho = material.fluid.density, g = 9.81;
if (material.mode !== 'physical' || material.materials.length !== 1 || m.id !== 'quartz-0p8mm')
  throw Error('single physical quartz fixture required');
const threshold = m.erosionShields * (m.density - rho) * g * m.diameter;
const responses = rows.map(([h, x, y, mass]) => {
  if (!(h > 0 && mass >= 0 && threshold > 0)) throw Error('invalid opening');
  const u = [x / h, y / h], speed = Math.hypot(...u);
  const shear = Math.hypot(...u.map(v => v * (rho * g * .025 ** 2 * speed / h ** (1/3))));
  const fraction = -Math.expm1(-.1 * Math.max(0,shear / threshold - 1) * .001);
  const values = [shear, fraction, mass * fraction];
  if (!values.every(Number.isFinite)) throw Error('non-finite diagnostic');
  return values;
});
process.stdout.write(JSON.stringify({threshold, responses}));
