// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const {win32} = require('node:path');
function sessionToken() { return crypto.randomBytes(32).toString('hex'); }
function validBackend(url) {
  try { const u = new URL(url); return u.protocol === 'http:' && u.hostname === '127.0.0.1' && !u.username && !u.password && u.pathname === '/' && !u.search && !u.hash; }
  catch { return false; }
}
function sameOrigin(url, origin) { try { return new URL(url).origin === origin; } catch { return false; } }
function safePathSegments(value) {
  return !/[\x00-\x1f]/.test(value) && !value.split(/[\\/]/).some(part => part === '..' || part === '.' || part.startsWith('~'));
}
function linuxPath(windowsPath) {
  if (typeof windowsPath !== 'string' || !safePathSegments(windowsPath) || !/^[a-z]:\\/i.test(windowsPath)) throw new Error('Selecione um arquivo em uma unidade local do Windows.');
  return '/mnt/' + windowsPath[0].toLowerCase() + '/' + windowsPath.slice(3).replaceAll('\\','/');
}
async function selectedFile(selected, resolve = fs.realpath, stat = fs.stat) {
  if (typeof selected !== 'string' || !safePathSegments(selected) || !/^[a-z]:\\/i.test(selected)) {
    throw new Error('Selecione um arquivo em uma unidade local do Windows.');
  }
  const folder = await resolve(win32.dirname(selected));
  const file = await resolve(selected);
  if (win32.relative(win32.dirname(selected), folder) !== '' ||
      win32.relative(selected, file) !== '' || !(await stat(file)).isFile()) {
    throw new Error('Selecione um arquivo regular na pasta escolhida, sem redirecionamento.');
  }
  linuxPath(file);
  return file;
}
module.exports = {sessionToken, validBackend, sameOrigin, linuxPath, selectedFile};
