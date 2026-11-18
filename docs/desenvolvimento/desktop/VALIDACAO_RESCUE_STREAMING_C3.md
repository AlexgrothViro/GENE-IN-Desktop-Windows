# Validação da compressão streaming do braço curto (C3)

## Escopo e motivo

C2 reduziu o resgate primário, mas a SRR35877151 ainda parou antes do laudo Evidence V2: o BLAST curto sem compressão tinha 4.149.796.301 bytes e o TSV atômico parcial de fragmentos chegou a 9.962.294.687 bytes. C3 comprime os blocos BLAST enquanto são produzidos e grava as tabelas grandes como gzip TSV, sem alterar consultas, parâmetros, linhas ou decisões.

O roteador mantém blocos gzip concatenados para `blastn-short.tsv.gz`; `blastn.tsv.gz`, `fragment_evidence.tsv.gz`, `hsp_evidence.tsv.gz` e `candidate_sequences.tsv.gz` são emitidos sem perda. Os leitores do Evidence V2, da analítica da interface, da validação de artefatos e do Evidence Graph reconhecem essas tabelas. A paginação da API percorre o TSV em streaming e mantém na memória somente a página solicitada. As estimativas de espaço reconhecem a saída gzip com crédito conservador máximo de 2:1; a margem fixa de segurança permanece.

Não houve mudança científica: BLAST+ continua reportando todo o banco, `max_target_seqs` cobre o painel, `blastn-short` continua cobrindo consultas de 20–100 pb, e os critérios de agregação, empate, competição, suporte e classificação não mudaram. Por isso C3 não acrescenta entrada em `MUDANCAS_CIENTIFICAS.md`.

## Equivalência e testes

- `test_compressed_profiles_match_plain_profiles`: BLAST real, blocos curtos em mais de um membro gzip; descompactar produz os mesmos bytes dos perfis TSV planos e a mesma saída combinada.
- `test_compressed_blast_input_and_fragment_output_are_lossless`: o `fragment_evidence.tsv.gz` descompactado é byte a byte idêntico ao TSV produzido da mesma entrada plana; os leitores retornam os mesmos campos e linhas.
- `test_b3_blast_blocks.py`, `test_rescue_streaming_equality.py`, `test_evidence_analytics.py`, `test_validate_run_artifacts_headers.py`, `test_candidate_summary.py`, `test_candidate_queries.py`, `test_hsp_evidence.py` e testes do Evidence Graph: **86 passaram, 71 subtestes passaram**.
- `test_u48_aggregate_disk.py`, `test_u49_aggregate_cleanup.py`, `test_u50_downstream_disk.py`, `test_u51_downstream_cleanup.py` e `test_validation_tracks.py`: **37 passaram**.
- `bash -n` passou para `run.sh`, `test_mapper_blast_e2e_real.sh` e `test_blast_e2e_real.sh`; `git diff --check` passou.

Os testes de painel sintético B0/C1 permanecem registrados em `VALIDACAO_AGREGACAO_STREAMING_C1.md`, com igualdade SHA-256 em 18/18 amostras. O teste de C3 confirma que a camada de compressão preserva os bytes do conteúdo.

## Repetição SRR35877151

**FALHOU no limite de recursos; laudo Evidence V2 incompleto.** Foi repetida em `cc30181da22f26b748794fec06b7f62b19659a98`, com FASTQs públicos preservados, Velvet k=31, um thread, banco primário e painel competitivo C2, perfis A+B+C e parâmetros registrados. A leitura foi interrompida de forma controlada durante `locus_building`, ao atingir o piso de disco do monitor.

- Execução: `/home/genein/streaming-c3-srr-velvet-cc30181`.
- Tempo até a interrupção: 3.523,54 s (58 min 43,5 s); saída do processo: `-15`, enviada pelo monitor.
- Pico do diretório da execução: 10.104.429.965 bytes; pico em `results`: 10.065.927.772 bytes; pico em `tmp`: 644.750.420 bytes.
- Pico de RSS da árvore do pipeline: 879.332 KiB (~859 MiB).
- Menor espaço livre observado: C: 3.068.108.800 bytes (~2,86 GiB); filesystem WSL: 1.001.667.833.856 bytes.
- Artefatos antes do cancelamento: resgate executado com FASTA de 118.160 reads, 30.116 reads candidatas, 3.060 fragmentos de contig de 20–100 pb; BLAST curto produziu 32.274 hits brutos e 388 filtrados. Evidence V2 concluiu os BLASTs e escreveu `fragment_evidence.tsv.gz` (~528 MB), mas o sorter de `build_loci.py` manteve 1.388 runs TSV não comprimidos e ultrapassou a meta de <5 GB antes de publicar o laudo.
- A interrupção tratou o estado como falha em `locus_building`; a `TemporaryDirectory` do sorter foi removida no encerramento. A execução isolada preserva o FASTQ, a montagem, os BLASTs comprimidos e o estado/log de falha. Não houve leitura de verdade conhecida nem comparação de sensibilidade; a SRR serve apenas como teste de recursos.

Evidências: `outputs/evidence/streaming-c3/srr-c3-summary.json`, `outputs/evidence/streaming-c3/srr-c3-telemetry.jsonl`, `outputs/evidence/streaming-c3/srr-c3-pipeline.log` e o estado `results/evidence/state/36290a02-ce9b-483c-baaf-94ce4fe3067c.json` no diretório da execução. O próximo ajuste de engenharia comprime os runs temporários do sorter de loci e repetirá a comparação byte a byte com a saída TSV não comprimida, sem mudar agrupamento ou critérios científicos.
