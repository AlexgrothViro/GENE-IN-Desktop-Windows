# SPDX-License-Identifier: GPL-3.0-or-later
"""Readable local artifact preview with explicit navigation; no artifact scripts."""
import html
from urllib.parse import quote


def document(name, text, run_id, download_url):
    back = '/#/results?run=' + quote(run_id, safe='')
    return ('<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width">'
            '<title>' + html.escape(name) + ' · Gene-In</title>'
            '<style>body{margin:0;font:16px system-ui;color:#123;background:#f1f6f6}'
            'nav{position:sticky;top:0;background:#092b36;padding:18px;display:flex;gap:24px}'
            'nav a{color:#fff}main{padding:24px;max-width:1200px;margin:auto}'
            'pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px monospace;line-height:1.5}'
            '</style><nav><a href="' + html.escape(back, quote=True) + '">← Voltar aos resultados</a>'
            '<a href="/#/home">Início</a><a href="' + html.escape(download_url, quote=True) + '">Baixar arquivo</a></nav>'
            '<main><h1>' + html.escape(name) + '</h1><pre>' + html.escape(text) + '</pre></main></html>').encode('utf-8')
