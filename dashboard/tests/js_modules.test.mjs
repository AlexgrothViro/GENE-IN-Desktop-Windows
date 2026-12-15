import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { elapsed, evidenceLabel, formatDate, jobLabel, normalizeStatus, runIdentity } from "../js/adapters.js";
import { createElement, replaceContent, setText } from "../js/dom.js";
import { analysisDimensions, conclusionLabel, outcomePanel, reviewNotice } from "../js/components.js";
import { optionalEvidenceControls, renderResults, renderTrack } from "../js/operational.js";
import { parseRoute, routeHref, startRouter } from "../js/router.js";
import { ACTIVE_JOB_STORAGE_KEY, activateJob, createStore, loadActiveJob, persistActiveJob } from "../js/state.js";
import { postForm } from "../js/api.js";
import { provenanceRows, renderAnalytics, renderComparison } from "../js/analytics.js";

test("upload preserves form bytes, reports progress and retains HTTP errors", async () => {
  const previous = globalThis.XMLHttpRequest;
  let instance;
  globalThis.XMLHttpRequest = class {
    constructor() { this.upload = {}; instance = this; }
    open(method, url) { this.method = method; this.url = url; }
    setRequestHeader() {}
    getResponseHeader() { return "application/json"; }
    send(body) { this.body = body; }
  };
  try {
    const body = { original: "unchanged form" }, progress = [];
    const response = postForm("/api/import-upload", body, (...values) => progress.push(values));
    assert.equal(instance.body, body);
    instance.upload.onprogress({ loaded: 5, total: 10, lengthComputable: true });
    instance.upload.onload();
    instance.status = 200;
    instance.responseText = '{"sample_id":"sample"}';
    instance.onload();
    assert.deepEqual(await response, { sample_id: "sample" });
    assert.deepEqual(progress, [[5, 10], [null, null]]);
    const rejected = postForm("/api/import-upload", body, () => {});
    instance.status = 409;
    instance.responseText = '{"error":"Confirme a substituição"}';
    instance.onload();
    await assert.rejects(rejected, error => error.status === 409 && error.message === "Confirme a substituição");
  } finally { globalThis.XMLHttpRequest = previous; }
});

const TEST_DIR = path.dirname(fileURLToPath(import.meta.url));
const MODULE_DIR = path.join(TEST_DIR, "..", "js");

function fakeDocument() {
  return {
    createElement(tagName) {
      return {
        tagName: tagName.toUpperCase(), attributes: new Map(), children: [], events: {}, dataset: {}, className: "", textContent: "",
        setAttribute(name, value) { this.attributes.set(name, String(value)); },
        getAttribute(name) { return this.attributes.get(name) || null; },
        addEventListener(name, listener) { this.events[name] = listener; }, append(...children) { this.children.push(...children); },
      };
    },
    createTextNode(value) { return { nodeType: 3, textContent: String(value) }; },
  };
}

test("a database limit error offers the original selection and does not offer an analysis rerun", async (t) => {
  const previous = { document: globalThis.document, location: globalThis.location, sessionStorage: globalThis.sessionStorage };
  globalThis.document = fakeDocument();
  globalThis.location = { hash: "" };
  const stored = new Map();
  globalThis.sessionStorage = { getItem: key => stored.get(key), setItem: (key, value) => stored.set(key, value) };
  t.after(() => Object.assign(globalThis, previous));
  const draft = { database: "custom", dbQuery: "selecao-ficticia" };
  activateJob(createStore({}), "banco-qa", "Preparando banco", draft);
  const store = createStore({ activeJob: loadActiveJob(), wizard: { sample: "amostra-qa" } });
  t.mock.method(globalThis, "fetch", async (url) => {
    assert.equal(url, "/api/job/banco-qa");
    return Response.json({ action: "build_db", status: "failed", failure_type: "DATABASE_LIMIT_EXCEEDED",
      failure_details: { records: 25001, limit: 20000 } });
  });

  const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
  const nodes = elements(await renderTrack(store, () => {}));
  assert.ok(nodes.some(node => node.textContent === "Consulta do banco acima do limite"));
  assert.ok(nodes.some(node => node.textContent.includes("25.001 registros") && node.textContent.includes("20.000")));
  assert.ok(!nodes.some(node => node.textContent === "Revisar e reexecutar"));
  nodes.find(node => node.textContent === "Voltar à seleção do banco").events.click();
  assert.equal(globalThis.location.hash, "#/new");
  assert.deepEqual(store.get().wizard, { sample: "amostra-qa", loaded: false, step: 1, ...draft });
  assert.equal(store.get().context.database, "Customizado: selecao-ficticia");
});

test("other database failures name their cause and keep the way back to the selection", async (t) => {
  const previous = { document: globalThis.document, location: globalThis.location, sessionStorage: globalThis.sessionStorage };
  globalThis.document = fakeDocument();
  globalThis.location = { hash: "" };
  const stored = new Map();
  globalThis.sessionStorage = { getItem: key => stored.get(key), setItem: (key, value) => stored.set(key, value) };
  t.after(() => Object.assign(globalThis, previous));
  const titles = {
    DATABASE_COUNT_UNAVAILABLE: "Contagem do banco indisponível",
    DATABASE_NO_RECORDS: "Consulta do banco sem registros",
    DATABASE_DOWNLOAD_INCOMPLETE: "Download do banco incompleto ou inválido",
  };
  for (const [failure_type, title] of Object.entries(titles)) {
    activateJob(createStore({}), "banco-qa", "Preparando banco", { database: "ptv", dbQuery: "" });
    const store = createStore({ activeJob: loadActiveJob(), wizard: {} });
    t.mock.method(globalThis, "fetch", async () => Response.json({ action: "build_db", status: "failed", failure_type,
      failure_message: "Mensagem fictícia." }));
    const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
    const nodes = elements(await renderTrack(store, () => {}));
    assert.ok(nodes.some(node => node.textContent === title), failure_type);
    assert.ok(nodes.some(node => node.textContent === "Voltar à seleção do banco"), failure_type);
    globalThis.fetch.mock.restore();
  }
});

test("tracking opens the matching result and an unknown ID does not substitute another run", async (t) => {
  const previous = globalThis.document;
  globalThis.document = fakeDocument();
  t.after(() => { globalThis.document = previous; });
  const newest = "fixture-newest", tracked = "fixture-tracked", missing = "fixture-missing";
  const store = createStore({ activeJob: { id: tracked, status: "done" } });
  t.mock.method(globalThis, "fetch", async (url) => {
    if (url === "/api/history") return Response.json({ runs: [
      { run_id: newest, sample: "Amostra recente", status: "done" },
      { run_id: tracked, sample: "Amostra acompanhada", status: "done" },
    ] });
    assert.equal(url, "/api/job/" + tracked);
    return Response.json({ id: tracked, action: "evidence_batch", status: "done" });
  });
  const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
  const selected = (node) => elements(node).find(item => item.getAttribute?.("id") === "results-run")?.value;

  const tracking = await renderTrack(store, () => {}, tracked);
  const href = elements(tracking).find(item => item.textContent === "Abrir resultados")?.getAttribute("href");
  assert.equal(href, "#/results?run=" + tracked);
  const linkedRun = new URLSearchParams(href.split("?")[1]).get("run");
  assert.equal(selected(await renderResults(store, linkedRun)), tracked);
  assert.equal(selected(await renderResults(store)), newest);

  const unavailable = elements(await renderResults(store, missing));
  const captions = unavailable.map(item => item.textContent);
  assert.ok(captions.includes("Execução não encontrada"));
  assert.ok(!captions.some(text => text?.includes("Amostra recente") || text?.includes("Amostra acompanhada")));
  assert.ok(unavailable.some(item => item.getAttribute?.("href") === "#/history"));
  assert.equal(store.get().context.sample, "—");
});

test("results distinguish files that failed this app's validation from an analysis that did not finish", async (t) => {
  const previous = globalThis.document;
  globalThis.document = fakeDocument();
  t.after(() => { globalThis.document = previous; });
  const store = createStore({});
  const message = "A execução não passou na validação integral do contrato Evidence V2 Alpha.2.";
  t.mock.method(globalThis, "fetch", async (url) => {
    assert.equal(url, "/api/history");
    return Response.json({ runs: [
      { run_id: "fixture-unvalidated", sample: "Amostra", status: "evidence_invalid", evidence_v2: true, run_dir: "fixture-unvalidated",
        compatibility_status: "EVIDENCE_INVALID", compatibility_message: message, job_status: "done" },
      { run_id: "fixture-failed", sample: "Amostra", status: "failed", evidence_v2: true, compatibility_status: "INCOMPLETE" },
    ] });
  });
  const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
  const texts = async (id) => elements(await renderResults(store, id)).map(item => item.textContent || "");

  const unvalidated = await texts("fixture-unvalidated");
  assert.ok(unvalidated.includes("Arquivos não validados"));
  assert.ok(unvalidated.some(text => text.startsWith("A análise terminou") && text.includes(message)));
  assert.ok(!unvalidated.some(text => text.includes("A análise não concluiu")));
  assert.ok(unvalidated.includes("Revalidar arquivos"));
  assert.ok(unvalidated.includes("Finalizada") && !unvalidated.includes("Interrompida"));

  const failed = await texts("fixture-failed");
  assert.ok(failed.some(text => text.includes("A análise não concluiu")));
  assert.ok(!failed.includes("Arquivos não validados"));
  assert.ok(failed.includes("Interrompida"));
});

test("review notices distinguish pending interpretation from experimental options", (t) => {
  const previous = { document: globalThis.document, Node: globalThis.Node };
  globalThis.document = fakeDocument();
  globalThis.Node = class {};
  t.after(() => Object.assign(globalThis, previous));
  const text = node => [node.textContent || "", ...(node.children || []).map(text)].join(" ");
  const notice = text(reviewNotice());
  for (const phrase of ["Em espera", "cobertura do genoma", "especificidade", "suporte zero"]) {
    assert.ok(notice.includes(phrase), phrase);
  }
  const options = text(optionalEvidenceControls(createStore({ wizard: {} })));
  assert.match(options, /decoy\) — Em desenvolvimento/);
  assert.match(options, /Remapeamento — Em desenvolvimento/);
  const fields = Object.freeze({ analysis_outcome: "DETECTED", reported_conclusion: "DETECTED" });
  const rendered = text(analysisDimensions(fields));
  assert.doesNotMatch(rendered, /DETECTED/);
  assert.equal(rendered.match(/avaliação em espera/g)?.length, 2);
  assert.equal(conclusionLabel("NOT_EVALUABLE"), "NOT_EVALUABLE");
});

test("recovery labels never turn a candidate into confirmed viral detection", () => {
  assert.equal(evidenceLabel("DETECTED"), "Candidatos para revisão humana");
  assert.equal(evidenceLabel("EVIDENCE_RECOVERED"), "Candidatos para revisão humana");
  assert.equal(evidenceLabel("NO_SIGNAL"), "Sem candidatos para revisão");
  assert.equal(evidenceLabel("NOT_EVALUABLE"), "Não avaliável");
});

test("rendered dimensions explain recovery in both user flows", () => {
  const previous = globalThis.document;
  const previousNode = globalThis.Node;
  globalThis.document = fakeDocument();
  globalThis.Node = class {};
  const text = (node) => [node.textContent || "", ...(node.children || []).map(text)].join(" ");
  try {
    const dimensions = text(analysisDimensions({ evidence_level: "DETECTED" }));
    assert.match(dimensions, /Candidatos para revisão/);
    assert.doesNotMatch(dimensions, /CANDIDATOS_PARA_REVISAO/);
    assert.doesNotMatch(dimensions, /DETECTED/);
    assert.match(text(outcomePanel("EVIDENCE_RECOVERED")), /não confirma origem viral nem espécie/);
  } finally { globalThis.document = previous; globalThis.Node = previousNode; }
});

test("router defaults safely and preserves repeated comparison runs", () => {
  assert.equal(parseRoute("").route, "home");
  assert.equal(parseRoute("#/unknown").route, "home");
  const parsed = parseRoute("#/compare?run=a&run=b");
  assert.equal(parsed.route, "compare");
  assert.deepEqual(parsed.params.getAll("run"), ["a", "b"]);
  assert.equal(routeHref("analytics", { run: "run 1" }), "#/analytics?run=run+1");
});

test("the analytics return link preserves the selected result even if the explorer cannot load", async () => {
  const { document: previousDocument, fetch: previousFetch } = globalThis;
  globalThis.document = fakeDocument();
  globalThis.fetch = async () => new Response("Unavailable", { status: 503 });
  try {
    const runId = "run & 1";
    const page = await renderAnalytics(runId);
    const link = page.children[0].children.at(-1).children[0];
    assert.equal(link.textContent, "Voltar aos resultados");
    const { route, params } = parseRoute(link.getAttribute("href"));
    assert.equal(route, "results");
    assert.equal(params.get("run"), runId);
  } finally {
    globalThis.document = previousDocument;
    globalThis.fetch = previousFetch;
  }
});

test("router registers and removes one hash listener", () => {
  const listeners = [];
  const removed = [];
  const win = {
    location: { hash: "#/home" },
    addEventListener(type, callback) { listeners.push([type, callback]); },
    removeEventListener(type, callback) { removed.push([type, callback]); },
  };
  const stop = startRouter(() => {}, win);
  assert.equal(listeners.length, 1);
  stop();
  assert.deepEqual(removed, listeners);
});

test("single store owns nested route, context, job and analytical state", () => {
  const store = createStore({ route: "home", context: { sample: "" }, analytics: { rows: [] } });
  let notifications = 0;
  const unsubscribe = store.subscribe(() => { notifications += 1; });
  store.set({ route: "analytics", context: { sample: "A" } });
  assert.deepEqual(store.get(), { route: "analytics", context: { sample: "A" }, analytics: { rows: [] } });
  assert.equal(notifications, 1);
  unsubscribe();
});

test("status adapter covers active, terminal, partial and incompatible states", () => {
  assert.equal(normalizeStatus("queued"), "running");
  assert.equal(normalizeStatus("done_with_warning"), "partial");
  assert.equal(normalizeStatus("LEGACY_INCOMPATIBLE"), "failed");
  assert.equal(jobLabel("cancelled"), "Cancelada");
  assert.equal(jobLabel("not_started"), "Não iniciada");
  assert.equal(runIdentity({ run_id: "r", status: "done", evidence_v2: true }).evidence, true);
  const official = runIdentity({ run_id: "r2", action: "pipeline", run_dir: "run-r2", paths: { run_report: "report.md" } });
  assert.equal(official.action, "pipeline");
  assert.equal(official.runDir, "run-r2");
  assert.deepEqual(official.paths, { run_report: "report.md" });
});

test("active job survives route changes and reloads in session storage", () => {
  const values = new Map();
  const storage = {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
    removeItem: (key) => values.delete(key),
  };
  const job = persistActiveJob({ id: "job-1", status: "queued", startedAt: "2026-08-24T10:00:00Z" }, storage);
  assert.equal(values.has(ACTIVE_JOB_STORAGE_KEY), true);
  assert.deepEqual(loadActiveJob(storage), job);
  persistActiveJob(null, storage);
  assert.equal(loadActiveJob(storage), null);
  values.set(ACTIVE_JOB_STORAGE_KEY, "not-json");
  assert.equal(loadActiveJob(storage), null);
});

test("elapsed time uses recorded timestamps and never invents an ETA", () => {
  assert.equal(elapsed("2026-08-24T10:00:00Z", "2026-08-24T11:02:03Z"), "1h 2min");
  assert.equal(elapsed(null), "Não medido");
  assert.match(formatDate("2026-08-24T10:00:00Z"), /24\/08\/2026/);
});

test("DOM helpers keep hostile backend text inert", () => {
  const doc = fakeDocument();
  const payload = "<img src=x onerror=alert(1)>";
  const node = createElement(doc, "div", { title: payload }, [payload]);
  assert.equal(node.attributes.get("title"), payload);
  assert.equal(node.children[0].textContent, payload);
  const container = { children: ["old"], replaceChildren() { this.children = []; }, append(...children) { this.children.push(...children); } };
  replaceContent(container, node);
  setText(node, payload);
  assert.deepEqual(container.children, [node]);
  assert.equal(node.textContent, payload);
});

test("application modules never assign innerHTML or use a CDN", () => {
  for (const name of fs.readdirSync(MODULE_DIR).filter((item) => item.endsWith(".js"))) {
    const source = fs.readFileSync(path.join(MODULE_DIR, name), "utf8");
    assert.equal(/\.innerHTML\s*=/.test(source), false, `${name} must not assign innerHTML`);
    assert.equal(/https?:\/\//.test(source), false, `${name} must stay offline`);
  }
  const html = fs.readFileSync(path.join(TEST_DIR, "..", "index.html"), "utf8");
  assert.match(html, /observable-plot-0\.6\.17\.min\.js/);
  assert.doesNotMatch(html, /https?:\/\//);
  assert.equal((html.match(/<script type="module"/g) || []).length, 1);
});

test("home uses the Gene-In masthead and route list instead of generic marketing copy", () => {
  const operational = fs.readFileSync(path.join(MODULE_DIR, "operational.js"), "utf8");
  const html = fs.readFileSync(path.join(TEST_DIR, "..", "index.html"), "utf8");
  assert.match(operational, /gi-masthead/);
  assert.match(operational, /hero-bg\.png/);
  assert.match(operational, /gi-routes/);
  assert.match(operational, /Análise metagenômica viral com evidência graduada/);
  assert.match(operational, /A recuperação de fragmentos curtos é complementar/);
  assert.doesNotMatch(operational, /Da amostra ao resultado/);
  assert.doesNotMatch(operational, /Próxima ação/);
  assert.match(html, /gi-appbar__brand[\s\S]*gene-in-logo\.png/);
  assert.match(html, /<title>Gene-In · Candidatos para revisão<\/title>/);
  assert.doesNotMatch(html, /Análises virais/);
  assert.doesNotMatch(html, /width="40" height="40"/);
});

test("sample import remains available in the guided flow", () => {
  const operational = fs.readFileSync(path.join(MODULE_DIR, "operational.js"), "utf8");
  assert.match(operational, /\/api\/import-upload/);
  assert.match(operational, /import_sample/);
  assert.match(operational, /zipfile/);
  assert.match(operational, /Importar por caminho/);
  assert.match(operational, /Gerar amostra DEMO/);
});

test("custom NCBI database remains available outside the catalog", () => {
  const operational = fs.readFileSync(path.join(MODULE_DIR, "operational.js"), "utf8");
  const advanced = fs.readFileSync(path.join(MODULE_DIR, "advanced.js"), "utf8");
  assert.match(operational, /Consulta do banco customizado no NCBI/);
  assert.match(operational, /db_query/);
  assert.match(operational, /CUSTOM_DATABASE/);
  assert.match(advanced, /Consulta do banco customizado no NCBI/);
  assert.match(advanced, /build-db-query/);
  assert.match(advanced, /build-db-taxid/);
  assert.match(advanced, /contig-db-query/);
  assert.match(advanced, /db_query: query/);
});

test("analysis communication preserves dimensions and integrity status", () => {
  const components = fs.readFileSync(path.join(MODULE_DIR, "components.js"), "utf8");
  const operational = fs.readFileSync(path.join(MODULE_DIR, "operational.js"), "utf8");
  const analytics = fs.readFileSync(path.join(MODULE_DIR, "analytics.js"), "utf8");
  for (const dimension of [
    "execution_status", "analysis_outcome", "evidence_level",
    "promotion_status", "control_status", "reported_conclusion",
  ]) {
    assert.match(components, new RegExp(dimension));
  }
  assert.match(operational, /evidence_pipeline/);
  assert.match(analytics, /condições configuradas/);
  assert.match(analytics, /if \(!summary\.validation\.valid\) return root/);
  assert.match(analytics, /Caveats indisponíveis/);
  assert.match(analytics, /validador de integridade/);
  assert.doesNotMatch(`${components}\n${analytics}\n${operational}`, /SHADOW_ONLY|teto público|canonical-e1/);
  assert.doesNotMatch(operational, /action: "pipeline"/);
  assert.doesNotMatch(`${components}\n${analytics}\n${operational}`, /é um resultado negativo/);
  assert.doesNotMatch(`${components}\n${analytics}`, /ausência viral"/);
});

test("provenance presents build, database hashes and parameter origins as readable rows", () => {
  const rows = provenanceRows({
    build_identity: {
      desktop: { version: "0.1.7", commit: "desktop-sha" },
      engine: { version: "2.0.2", commit: "engine-sha" },
    },
    database_identity: { index_set_sha256: "index-sha" },
    effective_parameters: { blast_word_size: 11 },
    parameter_origins: { blast_word_size: "default" },
    tools: { blastn: { version: "2.0", sha256: "tool-sha" } },
  });
  assert.deepEqual(rows.slice(0, 6), [
    { key: "build_identity.desktop.version", value: "0.1.7" },
    { key: "build_identity.desktop.commit", value: "desktop-sha" },
    { key: "build_identity.engine.version", value: "2.0.2" },
    { key: "build_identity.engine.commit", value: "engine-sha" },
    { key: "database_identity.index_set_sha256", value: "index-sha" },
    { key: "effective_parameters.blast_word_size", value: 11 },
  ]);
  assert.equal(rows[6].key, "parameter_origins.blast_word_size");
  assert.equal(rows[6].value, "padrão");
  assert.deepEqual(rows[7], {
    key: "tools", value: JSON.stringify({ blastn: { version: "2.0", sha256: "tool-sha" } }),
  });
});

test("comparison shows each recorded decoy configuration and keeps legacy unknowns", async (t) => {
  const prior = { document: globalThis.document, Node: globalThis.Node, getComputedStyle: globalThis.getComputedStyle };
  globalThis.document = fakeDocument();
  globalThis.Node = class {};
  globalThis.getComputedStyle = () => ({ getPropertyValue: () => "" });
  t.after(() => Object.assign(globalThis, prior));
  const ids = ["fixture-on", "fixture-off", "fixture-legacy"];
  const prefixes = ["/fixture/decoy", "", undefined];
  const runs = ids.map((run_id, index) => ({
    run_id,
    metadata: { sample_id: "Amostra fictícia" },
    validation: { status: "EVIDENCE_VALID" },
    provenance: { effective_parameters: { pipeline: { evidence: { composite_db: prefixes[index] } } } },
    gates: [],
  }));
  t.mock.method(globalThis, "fetch", async (url) => {
    if (url === "/api/history") {
      return Response.json({ runs: ids.map(run_id => ({ run_id, evidence_v2: true, valid_alpha2: true })) });
    }
    assert.match(url, /^\/api\/evidence\/analytics\/compare\?/);
    return Response.json({ runs, compatibility: { overlay_allowed: true } });
  });
  const view = await renderComparison(ids);
  const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
  const nodes = elements(view);
  assert.ok(nodes.some(node => node.textContent === "Versões e políticas compatíveis"));
  const table = nodes.find(node => node.tagName === "TABLE" && node.children[0].textContent === "Identidade e compatibilidade");
  assert.ok(table);
  const headers = table.children[1].children[0].children.map(node => node.textContent);
  const decoyIndex = headers.indexOf("Banco competitivo (decoy) — Em desenvolvimento");
  assert.ok(decoyIndex >= 0);
  const rows = table.children[2].children.map(row => row.children.map(cell => cell.children[0].textContent));
  assert.deepEqual(rows.map(row => [row[0], row[decoyIndex]]), [
    ["fixture-on", "Configurado"],
    ["fixture-off", "Sem banco configurado"],
    ["fixture-legacy", "Não registrado"],
  ]);
});

test("visual system exposes one token root and required semantic states", () => {
  const read = (name) => fs.readFileSync(path.join(TEST_DIR, "..", name), "utf8");
  const tokens = read("tokens.css");
  const components = read("gene-in.css");
  const css = read("styles.css");
  const all = `${tokens}\n${components}\n${css}`;
  assert.equal((tokens.match(/:root, \[data-theme="light"\]\s*\{/g) || []).length, 1);
  assert.equal((tokens.match(/^\[data-theme="dark"\]\s*\{/gm) || []).length, 1);
  assert.doesNotMatch(css, /:root\s*\{/);
  for (const state of ["loading", "empty", "unavailable", "blocked", "running", "done", "no_evidence", "not_evaluable", "failed", "cancelled", "partial", "shadow", "experimental", "not_applicable"]) {
    assert.match(all, new RegExp(`data-state=["']${state}["']`));
  }
  for (const outcome of ["EVIDENCE_RECOVERED", "NO_EVIDENCE_RECOVERED", "NOT_EVALUABLE"]) {
    assert.match(components, new RegExp(`data-outcome=["']${outcome}["']`));
  }
  assert.match(all, /prefers-reduced-motion/);
  assert.match(css, /advanced-entry--desktop/);
  assert.match(css, /primary-nav \.advanced-entry--mobile/);
  assert.match(css, /\.chart svg\[role="img"\]/);
  assert.doesNotMatch(css, /\.chart svg\s*\{/);
  assert.doesNotMatch(css, /Inter|box-shadow:\s*0/);
  assert.doesNotMatch(`${tokens}${components}${css}`, /https?:\/\//);
  assert.match(tokens, /url\("\/vendor\/fonts\//);
  const html = read("index.html");
  assert.match(html, /<html lang="pt-BR" data-theme="light">/);
  assert.match(html, /href="\/tokens\.css"[\s\S]*href="\/gene-in\.css"[\s\S]*href="\/styles\.css"/);
  assert.match(html, /<body class="gi-page">/);
  assert.match(html, /advanced-entry advanced-entry--mobile/);
  assert.match(html, /advanced-entry advanced-entry--desktop/);
  assert.match(html, /gene-in-logo\.png/);
  assert.match(html, /rel="icon" href="\/gene-in-symbol\.png"/);
  assert.doesNotMatch(html, /background:\s*#000/);
  for (const cell of ["environment", "database", "sample", "job"]) assert.match(html, new RegExp(`id="context-${cell}-cell"[^>]*data-state=`));
});

test("interface modules carry no emoji and read chart colors from tokens", () => {
  for (const name of fs.readdirSync(MODULE_DIR).filter((item) => item.endsWith(".js"))) {
    const source = fs.readFileSync(path.join(MODULE_DIR, name), "utf8");
    assert.doesNotMatch(source, /\p{Extended_Pictographic}(?<![✓✕×↻■◇△○—])/u, `${name} must not contain emoji`);
  }
  const charts = fs.readFileSync(path.join(MODULE_DIR, "charts.js"), "utf8");
  assert.doesNotMatch(charts, /#[0-9a-f]{6}/i);
  for (const name of ["--chart-target", "--chart-competitor", "--chart-depth", "--chart-pending", "--success", "--danger"]) {
    assert.match(charts, new RegExp(name));
  }
});

test("charts keep unmeasured (null) metrics out of the plotted values", async (t) => {
  const previous = { document: globalThis.document, getComputedStyle: globalThis.getComputedStyle, Plot: globalThis.Plot };
  let plotted;
  globalThis.document = { ...fakeDocument(), documentElement: {} };
  globalThis.getComputedStyle = () => ({ getPropertyValue: () => "" });
  globalThis.Plot = { barX(data) { plotted = data; return {}; } };  // sem plot(): o gráfico não é montado
  t.after(() => Object.assign(globalThis, previous));
  const { supportChart } = await import("../js/charts.js");
  const text = (node) => [node.textContent || "", ...(node.children || []).map(text)].join(" ");
  const unmeasured = supportChart([{ locus_id: "L1", unique_templates: null, distinct_starts: null, proper_pair_templates: null }]);
  assert.match(text(unmeasured), /Suporte não medido/);
  assert.equal(plotted, undefined);
  supportChart([{ locus_id: "L1", unique_templates: 0, distinct_starts: 0, proper_pair_templates: 0 }]);
  assert.deepEqual(plotted.map(row => row.value), [0, 0, 0]);
});

function trackEnvironment(t, job) {
  const previous = { document: globalThis.document, location: globalThis.location, sessionStorage: globalThis.sessionStorage };
  globalThis.document = fakeDocument();
  globalThis.location = { hash: "" };
  const stored = new Map();
  globalThis.sessionStorage = { getItem: key => stored.get(key), setItem: (key, value) => stored.set(key, value) };
  t.after(() => Object.assign(globalThis, previous));
  activateJob(createStore({}), "job-qa", "Execução", null);
  t.mock.method(globalThis, "fetch", async () => Response.json(job));
  return createStore({ activeJob: loadActiveJob(), wizard: {} });
}

test("a cancelled analysis still shows its partial outputs (achado #22)", async (t) => {
  const store = trackEnvironment(t, { action: "evidence_pipeline", status: "cancelled",
    run: { run_dir: "results/runs/ficticio", paths: {} } });
  const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
  const nodes = elements(await renderTrack(store, () => {}));
  assert.ok(nodes.some(node => node.textContent?.startsWith("Saídas parciais")), "partial outputs after cancel");
  assert.ok(nodes.some(node => node.textContent === "Revisar e reexecutar"));
});

test("an import is not offered a rerun of an analysis (achado #22)", async (t) => {
  for (const status of ["failed", "cancelled"]) {
    const store = trackEnvironment(t, { action: "import_sample", status, failure_message: "Arquivo recusado." });
    const elements = (node) => [node, ...(node.children || []).flatMap(elements)];
    const nodes = elements(await renderTrack(store, () => {}));
    assert.ok(!nodes.some(node => node.textContent === "Revisar e reexecutar"), status);
    globalThis.fetch.mock.restore();
  }
});

test("the raw assembler value builder is shown as Gene-In Builder (achado #22)", () => {
  const operational = fs.readFileSync(path.join(MODULE_DIR, "operational.js"), "utf8");
  assert.match(operational, /assemblerLabel\(wizard\.assembler\)/);
  assert.match(operational, /assemblerLabel\(c\.assembler\)/);
  assert.match(operational, /assemblerLabel\(p\.assembler\)/);
  assert.doesNotMatch(operational, /: wizard\.assembler\]/);
});
