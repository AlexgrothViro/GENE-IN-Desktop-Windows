# Diferença semântica em relação a 0694ec6

Os arquivos listados como `SAME` em `PROVA_BYTES_0694ec6.tsv` são o núcleo científico comparado nesta VM (apt: fastp 0.23.4, SPAdes 3.15.5, BLAST+ 2.12.0+), não o prefixo travado. A VM Windows, no commit `0d04e28`, já tinha o mesmo núcleo e `verify-pipeline` PASS.

Diferença intencional de bytes:

- `*_hit_contigs_summary.tsv` ganhou a coluna `reading_label`. `confidence_tier` continua com o código de máquina (`ACTIONABLE`, `REVIEW`). O FASTA de contigs não mudou.

Outras saídas que mudam e não entram na lista científica:

- `sample_evidence.json`: métrica não medida é `null` com `unavailable_metric_encoding=null`; proveniência com SHA-256 do TSV; `blast_parameter_source=external_manifest_path_size_sha256` só se caminho, tamanho e hash conferem; domínio pendente; braço curto com solicitado/executado/motivo.
- Documento antigo sem `unavailable_metric_encoding` ainda é lido: o zero placeholder de `0694ec6` é aceito. Documento novo recusa esse zero.
- `rpm_post_qc` do lote passa de `0.00000000` para `NA` quando o template não foi medido.
- Relatórios e rótulos de interface: texto de candidato para revisão humana, banner de banco efetivo, braço curto.

`GENEIN_ENV_DIR=/usr` nesta VM de nuvem: o CLI, já em `0694ec6`, faz `Path(sys.executable).parent.parent`. Com `/usr/bin/python3` isso é `/usr`, e `check_env.sh` exige `/usr/bin/python`, que aqui não existe. Não é efeito deste ramo. Na VM Windows o `verify-pipeline` passou.
