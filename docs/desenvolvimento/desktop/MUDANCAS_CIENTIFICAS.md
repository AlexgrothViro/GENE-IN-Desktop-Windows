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
