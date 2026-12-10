// SPDX-License-Identifier: GPL-3.0-or-later
// Achado #4 (parecer de 10/12/2026): manifesto inválido não vira "Manifesto importado: undefined".
import assert from "node:assert/strict";
import test from "node:test";

import { renderSettings } from "../js/advanced.js";
import { createStore } from "../js/state.js";

function fakeDocument(notifications) {
  return {
    createElement(tagName) {
      return {
        tagName: tagName.toUpperCase(), attributes: new Map(), children: [], events: {}, dataset: {}, className: "", textContent: "", value: "",
        setAttribute(name, value) { this.attributes.set(name, String(value)); },
        getAttribute(name) { return this.attributes.get(name) || null; },
        addEventListener(name, listener) { this.events[name] = listener; },
        append(...children) { this.children.push(...children); },
        remove() {},
      };
    },
    createTextNode(value) { return { nodeType: 3, textContent: String(value) }; },
    getElementById(id) { return id === "notifications" ? notifications : null; },
  };
}

const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
const text = (node) => [node.textContent, ...(node.children || []).map(text)].join(" ");

async function importWith(t, importResponse) {
  const previous = { document: globalThis.document, window: globalThis.window, location: globalThis.location };
  const toasts = [];
  globalThis.document = fakeDocument({ append: (item) => toasts.push(item) });
  globalThis.window = { setTimeout: () => 0 };
  globalThis.location = { hash: "", reload() {} };
  t.after(() => Object.assign(globalThis, previous));
  t.mock.method(globalThis, "fetch", async (url) => {
    if (url === "/api/evidence/manifests/import") return importResponse();
    if (url === "/api/evidence/manifests") return Response.json({ manifests: [] });
    if (url === "/api/config/environment") return Response.json({ ok: true, preflight: {} });
    if (url === "/api/evidence/config") return Response.json({ profile_id: "perfil", profile_version: "1" });
    if (url === "/api/config/env") return Response.json({ config: {} });
    if (url === "/api/targets") return Response.json({ targets: [] });
    if (url === "/api/dbs") return Response.json({ dbs: [] });
    return Response.json({});
  });
  const nodes = elements(await renderSettings(createStore({})));
  const select = nodes.find(node => node.attributes?.get("id") === "evidence-manifest");
  assert.ok(select, "seletor de manifesto ausente");
  const importButton = nodes.find(node => node.tagName === "BUTTON" && /importar manifesto/.test(node.textContent));
  assert.ok(importButton, "botão de importação ausente");
  await importButton.events.click();
  return { select, toasts: toasts.map(text) };
}

test("an invalid manifest answered with 200 is not added and shows the line errors", async (t) => {
  const { select, toasts } = await importWith(t, () => Response.json({ valid: false, errors: [{ row: 2, errors: ["arquivo inexistente"] }],
    error: "Linha 2: arquivo inexistente" }));
  assert.equal(select.children.length, 0);
  assert.ok(!toasts.some(message => message.includes("undefined")), toasts.join(" | "));
  assert.ok(toasts.some(message => message.includes("Linha 2: arquivo inexistente")), toasts.join(" | "));
});

test("an invalid manifest refused with 400 shows the server message", async (t) => {
  const { select, toasts } = await importWith(t, () => Response.json({ valid: false, error: "Linha 2: arquivo inexistente" }, { status: 400 }));
  assert.equal(select.children.length, 0);
  assert.ok(toasts.some(message => message.includes("Linha 2: arquivo inexistente")), toasts.join(" | "));
});

test("a valid manifest is added and selected", async (t) => {
  const { select, toasts } = await importWith(t, () => Response.json({ valid: true, manifest_id: "lote-ficticio" }));
  assert.equal(select.children.length, 1);
  assert.equal(select.value, "lote-ficticio");
  assert.ok(toasts.some(message => message.includes("Manifesto importado: lote-ficticio")));
});
