// SPDX-License-Identifier: GPL-3.0-or-later
'use strict';
// Keeps Windows from suspending while processing is active. The blocker is
// Electron's powerSaveBlocker; it is injected so the rule can be tested alone.
function createSleepGuard(blocker, onChange = () => {}) {
  let id = null;
  const held = () => id !== null && blocker.isStarted(id);
  function update(busy) {
    if (busy && !held()) {
      id = blocker.start('prevent-app-suspension');
      onChange(true);
    } else if (!busy && id !== null) {
      if (blocker.isStarted(id)) blocker.stop(id);
      id = null;
      onChange(false);
    }
  }
  return {
    update,
    // Every exit path (backend closed, quit, failed start) must call release.
    release: () => update(false),
    get active() { return held(); },
  };
}
module.exports = { createSleepGuard };
