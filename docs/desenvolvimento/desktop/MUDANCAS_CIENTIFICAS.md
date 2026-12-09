# Mudanças científicas — Desktop

## 09/11/2026 — Evidência graduada v1

Motivo: DETECTED/CANDIDATOS_PARA_REVISAO não distingue similaridade, atribuição no painel, suporte por reads e registro externo solicitado pelo autor.

Antes: todos os candidatos recebem o mesmo código de recuperação DETECTED. Depois: os códigos brutos continuam preservados e o laudo acrescenta uma interpretação por candidato, sem remover candidatos, alterar busca, montagem, QC, banco ou métricas.

Regras (scripts/evidence/graded_evidence.py):
- SINAL_POR_SIMILARIDADE: alinhamento recuperado, sem requisitos para atribuição satisfeitos.
- ATRIBUIDO_A_REFERENCIA: especificidade TARGET_SPECIFIC e taxonomia PANEL_TAXON_PREFERRED, sem empate AMBIGUOUS.
- SUPORTADO_POR_READS: atribuído e remapeamento SUPPORT_AVAILABLE com pelo menos 2 templates e 2 inícios distintos. É critério de suporte observado, não validação clínica nem prova de moléculas biologicamente independentes fora do método de deduplicação registrado.
- CONFIRMADO_EXTERNAMENTE: somente registro explícito do usuário, com referência, método PCR ou SEQUENCIAMENTO, identificador documental, autor e data. O software não verifica o ensaio. Pode coexistir com empate computacional, que permanece visível.

Empates AMBIGUOUS limitam a atribuição computacional ao primeiro nível. Falta de suporte ou cobertura continua null/não avaliado; não é convertida em zero. Sem candidatos: SEM_SINAL_RECUPERADO, não exclusão de presença viral.

Comparação antes/depois: graded-before-after.json contém os mesmos 3 documentos de amostras sintéticas arquivados na execução BLAST real inicial, seus hashes, código anterior, níveis novos e contagens idênticas antes/depois. Nenhuma busca foi repetida para essa mudança exclusivamente interpretativa; os mesmos resultados brutos foram reavaliados. Testes test_graded_evidence.py cobrem promoção, suporte ausente, empate e registro externo inválido/explicito. A suíte operacional completa será repetida no commit congelado final.

## 09/11/2026 — Lote sem RPM medido

Motivo: a recuperação sem remapeamento grava suporte null e RPM como NA. O avaliador de controles abortava o lote inteiro ao tentar converter esse NA, embora as análises individuais estivessem concluídas. Converter NA em zero produziria comparações falsas.

Antes/depois nas mesmas amostras: batch-controls-comparison/manifest.tsv e metrics.tsv preservam as duas entradas do caso transacional que revelou o erro. before.json registra a exceção `metric rpm_post_qc is not measured for sample sample-a`; after.json registra a amostra como NOT_EVALUATED, motivo MISSING_NORMALIZED_READ_SUPPORT, RPM/razões NA e controle como CONTROL_NOT_APPLICABLE. Os candidatos e alinhamentos não mudam.

Regra nova: quando falta RPM na amostra ou em um comparador do mesmo grupo, não calcular razão, ausência no controle ou suspeita de index hopping. Preservar o RPM da própria amostra quando medido; demais comparações ficam NA/não avaliadas. Valores presentes inválidos continuam erro. Para grupos totalmente medidos, fórmulas e limiar de razão permanecem idênticos. O teste de regressão inclui o mesmo caso medido (amostra 100, negativo 5 → CONTROL_BELOW_SAMPLE). Não há alteração de busca, montagem, limiares de alinhamento ou lista de candidatos.

## 10/11/2026 — Empate não avaliado

A apresentação inicial da evidência graduada usava `false/Não marcado` quando ambas as dimensões competitivas estavam NOT_EVALUATED. Agora usa `null/Não avaliado`. AMBIGUOUS continua `true/SIM — atribuição ambígua`; comparações medidas sem ambiguidade usam `false/Não observado no painel`. Nenhum candidato ou nível muda. Comparação sobre a mesma amostra positiva de UI 17dc66464e1f4cb59e6a241b5e33b3de: especificidade e taxonomia NOT_EVALUATED, nível SINAL_POR_SIMILARIDADE antes e depois; empate false antes, null depois. Artefato original permanece preservado no runtime; transcrição anterior em outputs/evidence/native-ui-positive-result.txt. O teste inclui o estado null e a ambiguidade verdadeira.

## 10/11/2026 — Compatibilidade de identidade NCBI no BLAST competitivo

Motivo: BLAST com banco criado por makeblastdb -parse_seqids retorna wrappers como ref|NC_001422.1|, enquanto o FASTA, os rótulos e o índice Bowtie2 usam NC_001422.1. A agregação conservava o wrapper e o remapeamento abortava por referência desconhecida. A normalização é tratada aqui conservadoramente como mudança científica de identidade, embora não altere busca, alinhamento, métricas, limiares ou regras de graduação.

Mudança: somente wrappers reconhecidos ref/gb/emb/dbj/tpg/tpe/tpd, opcionalmente com prefixo gi numérico, são convertidos para accession.version. A versão não é removida. Identificadores customizados com pipes não são adivinhados. Os campos BLAST originais continuam preservados em raw_fields e nos TSVs brutos assinados pelo manifesto.

Antes/depois nas mesmas reads VM_PHIX_POS, mesmo FASTA de referência, banco competitivo, rótulos, índice Bowtie2 e parâmetros: ncbi-identity-comparison/comparison.json. Antes (vm-supported-confirmed): falha `locus references unknown sequence ref|NC_001422.1|`. Depois (vm-supported-after): EVIDENCE_RECOVERED, remapeamento real SUPPORT_AVAILABLE; candidato principal com 286 templates únicos e 572 inícios distintos. Os TSVs BLAST brutos são byte a byte idênticos: SHA-256 61e851b8f48948139cb393d6aa8e2d26329d21b1ed5ba3158f4d3dda6d6d8397 antes e depois. Apenas run-id/diretório de saída diferem para preservar os resultados anteriores.

A graduação permanece SINAL_POR_SIMILARIDADE, com empate AMBIGUOUS marcado, pois a regra competitiva existente exige comparabilidade da cobertura da query e o decoy apresentou alinhamento muito curto. O suporte por reads não remove essa ambiguidade nem promove atribuição indevida. Essa comparação não valida sensibilidade/especificidade clínica. Regressão: test_ncbi_subject_identity.py cobre o wrapper NCBI, versão, classificação por rótulo, escores preservados, raw_fields e identificadores customizados intocados.

## 10/11/2026 — Suporte do controle de lote por alvo

O coletor rotulava o maior suporte da biblioteca com o alvo informado no manifesto, mesmo quando o suporte pertencia a outro vírus. Com a política pública, o controle positivo podia ser qualificado sem comprovar suporte para o alvo esperado.

Agora o numerador e os hashes de fragmentos usam a referência ou o rótulo taxonômico exato do alvo. O numerador é o máximo de templates únicos entre os loci correspondentes com suporte medido, preservando a regra de máximo dentro desse escopo. Loci do alvo medidos com zero continuam em zero. Um alvo sem locus com medição fica em NA. Um positivo exige suporte acima de zero para o alvo esperado e os gates aplicáveis. Se não houver alvo explícito ou um único alvo positivo no lote, as métricas por alvo ficam indisponíveis. A coleta das métricas de QC, a busca, a montagem, os alinhamentos, o remapeamento e a graduação por candidato permanecem iguais.

Antes/depois no mesmo artefato de uma execução real na VM-TESTE, `audit-science-dilutions-71d3816-POS_CTRL`. A amostra tem 4.000 pares, dos quais 800 vieram de PhiX `NC_001422.1`. FASTQ R1 SHA-256 `315e0c92e790938413f7a0f69b0e42f4e74eab41c4a486a2ecb9ef7c1ccece4d`. FASTQ R2 SHA-256 `3f814aeecdce3910e5016253bdea3de572e1bc23f087feda7e9bc84098b9bf55`. `sample_evidence.json` SHA-256 `eab37057167285e50e68150e65f519440b7179699c796226efff615400b56aba`. O remapeamento mediu 799 templates no PhiX. A comparação mudou apenas o alvo esperado da linha de controle para testar identidade e reutilizou a mesma evidência e o mesmo denominador de 8.000 reads.

| Alvo declarado | Antes em `71d3816` | Depois desta revisão |
|---|---|---|
| PhiX `NC_001422.1` | 99.875 RPM e QUALIFIED | 99.875 RPM e QUALIFIED |
| Lambda `NC_001416.1`, loci medidos sem suporte | 99.875 RPM e QUALIFIED | 0 RPM e NOT_QUALIFIED |
| T7 `NC_001604.1`, sem locus medido | 99.875 RPM e QUALIFIED | NA e NOT_QUALIFIED |

O teste de regressão cobre identificador de referência, rótulo do painel, zero medido, ausência de medição e hashes restritos ao alvo. A revisão conserva a política de não comparar grupos com RPM indisponível.

## 10/11/2026 — Identidade dos pares SRA no resgate

O cherry-pick `f86b779` (PR #2, origem `ca0e89e`) substitui a conversão AWK que confundia o ordinal do spot `.1` ou `.2` com um marcador do mate. O conversor preserva a identidade do spot e usa o arquivo ou a descrição do FASTQ para distinguir os mates. Os mesmos FASTQs ENA da SRR35877151, com MD5 `0c84b83d9d699402f3115adf40ac94e5` e `2a1b9bcd044057d3c83b98bf8175418a`, antes falharam na validação do FASTA por identificador duplicado. Depois, SPAdes e Velvet encaminharam ao BLAST 118.158 queries de resgate, com `SRR35877151.1/1`, `SRR35877151.1/2`, `SRR35877151.2/1` e `SRR35877151.2/2` distintos. A elegibilidade do resgate, a busca e os limiares não foram alterados por esse commit.

## 10/11/2026 — Apresentação da evidência e dos controles

Motivo: separar a triagem exploratória de atribuição, suporte medido e registro do ensaio externo. O nível externo passa a `CONFIRMACAO_EXTERNA_REGISTRADA`, com alias de leitura de `CONFIRMADO_EXTERNAMENTE`. O laudo exibe os valores observados por candidato e discrimina zero medido de NA. Dois templates e dois inícios continuam a mesma convenção interna de suporte. O painel e o Markdown mostram a contagem dos sinais por similaridade, com linhas consultáveis em uma seção recolhida. Em lote, o relatório usa a presença e o maior suporte medido da mesma referência nas amostras negativas, separadamente da avaliação de RPM. Nenhum limiar, busca, alinhamento, métrica ou grau computacional foi alterado.

Antes/depois com os mesmos documentos assinados do lote `audit-science-dilutions-71d3816`. Antes todos os sinais ficavam na tabela principal. Depois, `POS_CTRL` tem 821 sinais recolhidos e 6 linhas com suporte, `DIL_000_1` tem 448 sinais recolhidos e zero linhas com suporte, e `DIL_384_1` tem 794 sinais recolhidos e 6 linhas com suporte. Todos esses sinais nível 1 receberam a marca de referência também observada no negativo do lote. Um registro PCR de teste sobre o mesmo candidato passou do rótulo antigo ao novo. Nenhum ensaio externo real foi declarado. Comparação e trechos integrais em `outputs/evidence/approved-report-comparison/`. O laudo de RPM explica o numerador por locus e por que alvo sem correspondência permanece NA.

## 09/12/2026 — Negativo limpo como zero medido no lote

Motivo: a comparação com o Motor de 09/12/2026 (achado 5 em `RESULTADOS.md`) mostrou o problema. Quando o controle negativo não tinha locus do alvo, o coletor gravava `NA`, e o avaliador não compara amostra com negativo `NA`. Uma amostra com 58 RPM medidos e negativo limpo terminava `NOT_EVALUATED` (`MISSING_NORMALIZED_READ_SUPPORT`). O lote bom mais comum nunca chegava a `DETECTED`.

Antes (`collect_batch_metrics.py`): todo papel usava o maior suporte medido entre os candidatos do alvo. Sem candidato do alvo, gravava `NA`.

Depois:

- Os controles negativos (`negative_*`) somam os candidatos e os loci exploratórios do alvo com suporte medido (`SUPPORT_AVAILABLE`).
- Sem nenhum locus do alvo, o negativo recebe `0` medido só quando:
  - `provenance.parameters.blast_search_complete` é `true`;
  - e a etapa `read_remapping` está `done` em `run_state.json`.
- Faltando qualquer um dos dois, continua `NA`.
- Um locus do alvo que existe mas não foi medido continua `NA`.
- Amostras e positivos continuam contando só os candidatos.

O avaliador, as fórmulas, a razão mínima e os limiares não mudaram.

Contar os loci exploratórios no negativo é mais conservador. Um hit curto, ou com melhor hit fora do alvo, que tenha reads do alvo medidas no negativo agora entra no máximo do negativo e pesa contra a amostra.

Antes e depois, com as mesmas execuções sintéticas de `comparacao-motor/` (lote `ideal`: amostra com 58 RPM, negativo S3 sem locus do alvo, busca completa e remapeamento feito):

- antes: amostra `NOT_EVALUATED`, negativo `NA`;
- depois: amostra `CONTROL_NOT_DETECTED`, negativo `0`.

No lote `certo`, a amostra S2 não tem reads nem remapeamento e continua `NOT_EVALUATED`.

Regressão: `scripts/tests/evidence/test_batch_control_support.py` cobre:

- o zero medido;
- o `NA` sem remapeamento ou com busca incompleta;
- o locus exploratório medido no negativo;
- o numerador da amostra restrito aos candidatos.

Sem a mudança, os testes do zero medido e do locus exploratório falham. O Motor recebeu a mesma regra.
