# Comparação Desktop × Motor (09/12/2026)

Scripts que reproduzem a comparação registrada em `../RESULTADOS.md`. Os dados são sintéticos e gerados com semente fixa. Não há dados de usuário.

1. `make_inputs.py SAIDA/in` cria os dois bancos competitivos (IDs locais e accessions do NCBI, ambos com `-parse_seqids`), os 8 cenários de consulta e as reads. Precisa de `makeblastdb` e `bowtie2-build` no PATH.
2. `run_all.sh` roda os cenários pela etapa de evidência de cada repositório.
3. `compare.py SAIDA` compara as saídas: tabelas linha a linha, mais o veredito e o JSON da evidência.
4. `batch_diff.sh` avalia os controles de lote de cada repositório sobre as próprias execuções e aplica o estado ao veredito.
5. `sra_rescue.sh` compara a conversão do resgate com cabeçalhos do SRA: o trecho AWK do Motor antes da correção (lido da revisão `MOTOR_OLD_REF`, padrão `457873e`), o conversor atual do Motor e o do Desktop.
6. `contrato_cruzado.py DESKTOP_REPO MOTOR_REPO SAIDA [SAIDA ...]` valida cada `sample_evidence.json` das rodadas com o validador dos dois repositórios, cada um em um processo próprio.
7. `painel_cruzado.sh` abre o painel de cada aplicativo nas execuções do outro e nas próprias, pelos serviços do painel (`painel_api.py`) e no Chromium (`painel_navegador.js`, que precisa do Playwright). Usa worktrees descartáveis em `$DIFF_DIR/painel`.

Variáveis de ambiente:

| Variável | Conteúdo |
|---|---|
| `DIFF_DIR` | Pasta de saída |
| `DESKTOP_REPO`, `MOTOR_REPO` | Cópias dos dois repositórios |
| `DESKTOP_VENV`, `MOTOR_VENV` | Ambiente Python com o pacote `genein` instalado de cada repositório |
| `BLAST_BIN` | Pasta do BLAST+ |

`resumo.json` traz o resultado da última rodada registrada, depois das correções de 09/12/2026, inclusive a do contrato (achado 6). As revisões do Desktop e do Motor estão citadas em `../RESULTADOS.md`.
