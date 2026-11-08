'use strict';
const crypto = require('node:crypto');
function sessionToken() { return crypto.randomBytes(32).toString('hex'); }
function validBackend(url) {
  try { const u = new URL(url); return u.protocol === 'http:' && u.hostname === '127.0.0.1' && !u.username && !u.password && u.pathname === '/' && !u.search && !u.hash; }
  catch { return false; }
}
function sameOrigin(url, origin) { try { return new URL(url).origin === origin; } catch { return false; } }
function linuxPath(windowsPath) {
  if (typeof windowsPath !== 'string' || /[\x00-\x1f]/.test(windowsPath) || !/^[a-z]:\\/i.test(windowsPath)) throw new Error('Selecione um arquivo em uma unidade local do Windows.');
  return '/mnt/' + windowsPath[0].toLowerCase() + '/' + windowsPath.slice(3).replaceAll('\\','/');
}
module.exports = {sessionToken, validBackend, sameOrigin, linuxPath};
