# Validação do resgate streaming e comprimido (C2)

## Escopo

Commit `e499c6f37e12dca85a15c722aa070633358aba20`. A mudança preserva parâmetros, consultas e regra de deduplicação: os TSVs internos passam a ser comprimidos sem perda; a deduplicação usa uma tabela temporária por query; o filtro e o relatório leem o conteúdo comprimido sem mudar os campos dos candidatos. A saída por query fica ordenada por `qseqid`.

## A/B e testes

- Contra o roteador histórico B2 com BLAST+ 2.17.0: multiconjunto de todas as linhas por perfil idêntico; candidatos do resgate comparados por `qseqid` e idênticos em todos os campos. Cobertura do teste: quatro combinações de modo de resgate e threads, com hits reais e sem hits.
- Entrada BLAST comprimida produz os mesmos candidatos e decisões que a entrada TSV não comprimida; o ledger comprimido descomprime para o mesmo conteúdo TSV.
- Testes direcionados: `test_blast_sorted_dedupe.py`, `test_rescue_streaming_equality.py`, `test_b3_blast_blocks.py` e `test_b3_router_cleanup.py`: 20 passaram, mais 11 subtestes. `bash -n` passou para `sample_steps.sh` e `report_minimal.sh`.
- BLAST+ da execução: 2.17.0+; os perfis mantiveram `max_target_seqs=50`, `blastn-short`, `word_size=7`, `evalue=1000` e o convencional `word_size=11`. A faixa de fragmentos permaneceu 20–100 pb.

## SRR35877151 com Velvet

Mesmo FASTQ, Velvet k=31, um thread, perfis A/B e bancos primário/competitivo da C1. O braço de resgate primário terminou:

- 118.160 reads no FASTA de busca; 23.180 reads entre 20 e 100 pb ativaram o resgate.
- BLAST bruto lógico: 38.914.701 alinhamentos. TSV comprimido: 445.113.737 bytes; candidatos: 30.116; IDs lidos: 116.105; ledger de decisões gzip: aproximadamente 45 MB.
- O laudo legado registrou os 38.914.701 alinhamentos e o ledger `.tsv.gz`. O pico observado durante a rota do resgate primário ficou em cerca de 3,61 GB no diretório do run, durante a transição do TSV curto bruto para gzip.

A etapa Evidence V2 começou, mas esta versão deixou `blastn-short.tsv` sem compressão e gravou `fragment_evidence.tsv` em disco. O monitor encerrou a tentativa antes do laudo Evidence V2 ao chegar ao limite de espaço livre do C:. Resumo: pico do diretório 14.875.257.660 bytes; temporários 4.335.457.866 bytes; resultados/staging 14.836.781.387 bytes; RSS máximo 1.472.136 KiB; duração 3.255,71 s; espaço livre mínimo no C: 2.922.930.176 bytes. No instante do corte, havia 4.149.796.301 bytes de BLAST curto e 9.962.294.687 bytes no arquivo atômico parcial de fragmentos.

Evidências: `outputs/evidence/streaming-c2/srr-c2-summary.json`, `outputs/evidence/streaming-c2/srr-c2-telemetry.jsonl`, `outputs/evidence/streaming-c2/srr-c2-pipeline.log` e o run preservado em `/home/genein/streaming-c2-srr-velvet-e499c6f/`. Foi removido somente o arquivo atômico temporário incompleto `.fragment_evidence.tsv.ipieh4cm.tmp` depois de confirmada a interrupção. A tentativa **falha** o limite total de menos de 5 GB; a rota do resgate primário, isoladamente, teve redução grande, mas a rota Evidence V2 também precisa de compressão sem perda.

## Próxima etapa

C3 vai comprimir cada bloco BLAST conforme é produzido, aceitar esses streams gzip no agregador e emitir `fragment_evidence.tsv.gz` atomicamente. Leitores e validadores devem consumir gzip sem alterar o conteúdo lógico. A execução SRR será repetida desde o início em outro diretório novo e terá novo pico medido.
