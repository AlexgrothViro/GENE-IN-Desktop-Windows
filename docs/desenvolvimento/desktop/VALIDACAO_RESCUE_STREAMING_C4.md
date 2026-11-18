# Validação do sorter comprimido de loci (C4)

## Escopo

C4 grava os runs do sorter externo de loci em gzip, mantendo os mesmos registros TSV, a mesma chave de ordenação, `gap-bp`, agrupamento de intervalos e cálculo dos campos. Runs consumidos continuam sendo removidos após uma mesclagem bem-sucedida. Não houve mudança de parâmetro ou regra científica; `MUDANCAS_CIENTIFICAS.md` não recebe entrada para C4.

## Equivalência com B0

- `test_u50_downstream_disk.py`, `test_u51_downstream_cleanup.py`, `test_u48_aggregate_disk.py` e `test_u49_aggregate_cleanup.py`: **20 passaram em 5,48 s**.
- Os loci foram recalculados com os arquivos fragmentários B0 preservados em `/home/genein/agg-stream-ab/b0/` e comparados byte a byte com os loci B0 já arquivados. Resultado: **18/18 SHA-256 idênticos**, incluindo o positivo, negativos, mistura PhiX/Lambda e todas as réplicas de diluição 24/96/384. Comparação: `outputs/evidence/streaming-c4/loci_ab.json`; saídas C4: `outputs/evidence/streaming-c4/c4/`.
- `test_compressed_external_sort_matches_plain_through_run_reduction` cobre mais de 64 runs e confirma que o merge gzip e o merge plano retornam exatamente as mesmas linhas ordenadas.

## Recurso na SRR35877151

**Não avaliado até a conclusão.** A execução C3 completa no commit `cc30181` atingiu 10.104.429.965 bytes em `locus_building`; C4 foi então executado isoladamente sobre o `fragment_evidence.tsv.gz` preservado para medir a correção do sorter.

- Commit: `6ce3069` (`perf: compress locus sort spill runs`).
- Entrada: `/home/genein/streaming-c3-srr-velvet-cc30181/results/evidence/.staging/36290a02-ce9b-483c-baaf-94ce4fe3067c/fragment_evidence.tsv.gz` (~528 MB).
- O monitor interrompeu a medição após 60,18 s com exit `143`: o C: caiu de 4.648.218.624 para 2.102.779.904 bytes livres, abaixo do piso de 3 GiB. No último registro, o diretório isolado tinha 83.350.835 bytes de runs temporários gzip. Não há saída de loci completa, então esse valor não é o pico final do C4.
- Após o SIGTERM, a `TemporaryDirectory` removeu os runs parciais; o diretório isolado ficou com 8 KiB. O `fragment_evidence.tsv.gz` C3 e demais evidências anteriores foram preservados. O filesystem WSL reportava 941 GiB livres; o gargalo foi o C: de 100 GiB, que estava com 3,17 GiB livres após a limpeza do temporário.
- `fstrim` reportou 991,6 GiB descartados no sistema de arquivos WSL, mas o espaço livre do C: não aumentou materialmente. O modo esparso da distro foi habilitado; isso também não recuperou espaço nesta medição.

Evidências da tentativa: `outputs/evidence/streaming-c4/srr-loci-c4-summary.json`, `outputs/evidence/streaming-c4/srr-loci-c4-telemetry.jsonl` e `outputs/evidence/streaming-c4/srr-loci-c4.log`. A conclusão da SRR com C4, incluindo loci e laudo, permanece pendente por falta de espaço físico verificável na VM.
