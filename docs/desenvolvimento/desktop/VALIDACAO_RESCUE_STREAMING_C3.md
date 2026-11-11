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

Os testes de painel sintético B0/C1 permanecem registrados em `VALIDACAO_AGREGACAO_STREAMING_C1.md`, com igualdade SHA-256 em 18/18 amostras. O teste de C3 confirma que a camada de compressão preserva os bytes do conteúdo; a repetição SRR completa neste commit ainda está pendente e definirá o pico medido de disco, RAM, tempo e conclusão do laudo.

## Repetição SRR35877151

**Pendente.** Deve usar os FASTQs públicos preservados, Velvet k=31, um thread, banco primário e painel competitivo da execução C2, mesmo perfil A+B+C e mesmos parâmetros. Executar em um diretório de resultados novo, manter evidências de monitoramento, e comparar o conjunto de referências ≥ `ATRIBUIDO_A_REFERENCIA`; esta amostra não tem verdade conhecida e não mede sensibilidade.
