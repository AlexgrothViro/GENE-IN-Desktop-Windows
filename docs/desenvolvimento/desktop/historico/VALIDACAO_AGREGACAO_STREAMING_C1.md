# Validação da agregação streaming (C1)

## Motivo e escopo

Em B0, `aggregate_hsps.py` já trabalhava uma query por vez, mas acumulava linhas agregadas largas em blocos no disco e fazia uma ordenação externa global antes de gravar `fragment_evidence.tsv`. O custo desse staging crescia com todo o relatório BLAST, mesmo quando cada grupo de hits já podia ser concluído por query.

C1 ordena as queries independentes no FASTA escrito por `blast_router.py`, valida a ordem dos TSVs BLAST, faz merge streaming dos perfis por `qseqid`, agrega cada query e grava a tabela final atomicamente. Os spills de uma query são removidos assim que ela termina; os runs intermediários de merge também são apagados depois de cada merge bem-sucedido. Entradas BLAST externas continuam usando o caminho que ordena linhas sem pressupor ordem de query. Nenhum parâmetro de BLAST, alinhamento, elegibilidade, competição, suporte ou nível de evidência foi alterado.

## A/B em controles e diluições

B0 é o agregador do commit `a8d81a5955ffaf989b84fcfd13d033ac6cb49d68`. Foram reutilizados os relatórios BLAST preservados das mesmas 18 amostras sintéticas já executadas com BLAST+ 2.17.0. Em C1, as linhas foram apenas ordenadas de forma estável por `qseqid` antes da agregação; não foram descartadas nem modificadas.

Resultados:

- `fragment_evidence.tsv`: 18/18 SHA-256 idênticos.
- `locus_evidence.tsv`, `hsp_evidence.tsv` e `competitive_hits.tsv`: 18/18 SHA-256 idênticos por artefato.
- `sample_evidence.json`, recalculado pelo classificador atual com os mesmos arquivos de suporte por reads, cobertura e proveniência: 18/18 SHA-256 idênticos. Portanto, candidatos, níveis, suporte (templates e inícios), estados de empate e os campos de qualificação individual não mudaram.
- A qualificação de controles de lote permanece a registrada na execução sintética preservada; o processamento C1 não alterou qualquer entrada consumida por essa avaliação. As métricas e estados originais estão arquivados em `audit-science-synthetic-results/results/evidence/runs/audit-science-dilutions-71d3816/batch_evidence.json`.

As comparações com hashes por amostra estão em `outputs/evidence/streaming-c1/downstream_ab.json` e `outputs/evidence/streaming-c1/classification_ab.json`. Os arquivos B0/C1 completos e os TSVs downstream permanecem na VM em `/home/genein/agg-stream-ab/` e em `outputs/evidence/streaming-c1/`.

## Verificações

- `scripts/tests/test_u48_aggregate_disk.py` e `scripts/tests/test_u49_aggregate_cleanup.py`: 10 passaram.
- `scripts/tests/test_b3_blast_blocks.py`, `scripts/tests/test_candidate_queries.py` e `scripts/tests/evidence/test_blast_specificity_integrity.py`, com BLAST+ 2.17.0 disponível no `PATH`: 23 passaram.
- A rota streaming recusa TSV fora de ordem antes de promover a saída; o caso está coberto por teste. As fixtures históricas seguem cobertas pela suíte completa, ainda a repetir no commit final.
- SRR35877151 completa com Velvet, commit `b123996b80d3e3259bbdcaf491389241558c9a94`, BLAST+ 2.17.0 e os parâmetros preservados: a tentativa foi interrompida pelo monitor de segurança depois que o espaço livre no C: caiu abaixo de 3 GiB. Não chegou ao laudo. O pico observado do diretório de execução foi 11.252.714.307 bytes (20 min 27 s); pico de RSS do processo 878.708 KiB; menor espaço livre no C: 3.137.208.320 bytes. Portanto, C1 **falha** a meta de menos de 5 GB para a amostra real.
- No último inventário antes da interrupção, os intermediários dominantes eram o SQLite da deduplicação do resgate (7.587.680.256 bytes) e os TSVs BLAST temporários short + conventional (3.584.962.936 bytes). Esse estágio do resgate primário ocorre antes do agregador Evidence V2; C1, sozinho, não reduz seu pico.
- Evidências desta tentativa: `outputs/evidence/streaming-c1/srr-c1-summary.json`, `outputs/evidence/streaming-c1/srr-c1-telemetry.jsonl` e `outputs/evidence/streaming-c1/srr-c1-pipeline.log`. Foram removidos somente os dois diretórios temporários BLAST criados por essa tentativa; FASTQs, montagem e resultados parciais foram preservados em `/home/genein/streaming-c1-srr-velvet-b123996/`.
