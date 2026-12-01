// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
// Disk checks and the optional data location chosen before the environment exists.
const fs = require('node:fs/promises');
const { win32 } = require('node:path');

const GIB = 1024 ** 3;
// Estimates, not measurements: no recorded size of the complete environment exists.
// Below the floor a first preparation cannot fit; below the warning it may not.
const PREPARE_SPACE = {
  firstInstall: { blockBelow: 4 * GIB, warnBelow: 12 * GIB },
  codeOnly: { blockBelow: 1 * GIB, warnBelow: 2 * GIB },
};
const gib = bytes => (bytes / GIB).toFixed(1).replace('.', ',') + ' GB';

function assessPrepareSpace(freeBytes, { needsEnvironment }) {
  const limits = needsEnvironment ? PREPARE_SPACE.firstInstall : PREPARE_SPACE.codeOnly;
  if (!Number.isFinite(freeBytes) || freeBytes < 0) return { level: 'unknown', message: 'Não foi possível medir o espaço livre; a preparação continuará.' };
  if (freeBytes < limits.blockBelow) {
    return { level: 'block', message: `Espaço insuficiente no disco do ambiente: ${gib(freeBytes)} livres; a preparação precisa de pelo menos ${gib(limits.blockBelow)} (estimativa). Libere espaço e repita. Nada foi alterado.` };
  }
  if (freeBytes < limits.warnBelow) {
    return { level: 'warn', message: `Pouco espaço livre no disco do ambiente: ${gib(freeBytes)}. A preparação pode falhar abaixo de ${gib(limits.warnBelow)} (estimativa), e as análises exigem espaço adicional.` };
  }
  return { level: 'ok', message: `Espaço livre no disco do ambiente: ${gib(freeBytes)}.` };
}

// Free bytes of the volume holding `directory`, climbing to an existing parent.
async function freeBytes(directory, statfs = fs.statfs) {
  let current = directory;
  for (;;) {
    try {
      const volume = await statfs(current);
      return volume.bavail * volume.bsize;
    } catch (error) {
      const parent = win32.dirname(current);
      if (error.code !== 'ENOENT' || parent === current) throw error;
      current = parent;
    }
  }
}

// The WSL virtual disk must live on a local drive; network shares are refused.
async function validateDataRoot(selected, { realpath = fs.realpath, stat = fs.stat, probe } = {}) {
  if (typeof selected !== 'string' || /[\x00-\x1f]/.test(selected) || !/^[a-z]:\\/i.test(selected) ||
      selected.split(/[\\/]/).some(part => part === '..' || part === '.')) {
    throw new Error('Escolha uma pasta em uma unidade local do Windows (por exemplo D:\\Dados).');
  }
  const folder = await realpath(selected);
  if (!/^[a-z]:\\/i.test(folder)) throw new Error('Escolha uma pasta em uma unidade local; pastas de rede não são aceitas.');
  if (!(await stat(folder)).isDirectory()) throw new Error('Escolha uma pasta existente.');
  const target = win32.join(folder, 'Gene-In Desktop');
  // Prove that the folder accepts writes before recording it.
  await (probe || (async directory => {
    await fs.mkdir(directory, { recursive: true });
    const marker = win32.join(directory, '.genein-write-test-' + process.pid);
    await fs.writeFile(marker, '', { flag: 'wx' });
    await fs.unlink(marker);
  }))(target);
  return target;
}

module.exports = { GIB, PREPARE_SPACE, assessPrepareSpace, freeBytes, validateDataRoot };
