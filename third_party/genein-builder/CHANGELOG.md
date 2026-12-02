# Mudanças

## 1.0.2 — 02/12/2026

Limiares, filtro e montagem não mudam: com as mesmas entradas, os produtos são os mesmos da 1.0.1.

- `indice`: antes de criar a pasta, confere se o `minimap2 -d` da maior parte cabe na memória disponível (o menor entre
  `MemAvailable` e o limite do cgroup) e, se não couber, recusa dizendo o menor `--partes` que cabe. Antes, um genoma
  grande num WSL de 8–16 GB fazia o kernel matar o minimap2 sem explicação. A estimativa (7 bytes por base + 200 MB)
  vem de cinco medidas em genomas aleatórios de 25 a 400 Mb (pico de 6,6 a 8,4 bytes por base; 2,76 GB para 400 Mb),
  numa máquina; é envoltória, não teto garantido.
- No Windows sem WSL, o `genein-builder` sai com código 2 e diz para rodar pelo WSL2, em vez de falhar ao importar
  módulos de Linux (PR #59).
- README: a entrega ao motor Gene-In 2.0.2 passa a ser `genein run --builder-dir` (o motor ganhou essa entrada), no
  lugar do coletor chamado à mão; as leituras não montadas entram inteiras a partir de 20 pb, como no Desktop. Duas sobras de código (uma f-string sem campo, um import) removidas.

## 1.0.1 — 01/12/2026

Correções da revisão de QA de 01/12/2026, antes da publicação. Limiares, filtro e montagem não mudam: com as mesmas
entradas, os produtos são os mesmos da 1.0.0.

- Índice cortado ou trocado: o `indice` grava em `indices.json` o tamanho e o SHA-256 de cada parte, e o `run`
  confere antes de criar a saída, também quando uma parte `.mmi` é passada direto (sem a pasta) e o `indices.json`
  ao lado a registra. Antes, um `.mmi` cortado em 90% (cópia interrompida) era aceito e o filtro deixava
  passar 63,8% dos pares do hospedeiro sem aviso. Índices anteriores, sem a conferência, seguem com um aviso.
- Interrupção: Ctrl+C, SIGTERM e terminal fechado encerram também o MEGAHIT e o minimap2 (cada um roda no seu grupo
  de processos) e o manifesto fica `estado: interrompido`, em vez de `em_execucao` com o MEGAHIT órfão. Sai com
  código 130, sem traceback.
- Memória: o portão usa o menor entre `MemAvailable` e o que cabe no limite do cgroup (`memory.max`), em vez de só o
  da máquina; antes, com 300 MB de limite, o portão via 11 GB e o minimap2 era morto pelo kernel.
- Erros de sistema (pasta sem permissão, `indices.json` ilegível, gzip corrompido) viram uma mensagem curta, sem
  traceback.
- README: instalação pela tag pública, sem `gh auth`; requisitos de memória e disco; a seção "Entrega ao Gene-In"
  descreve o Desktop 0.1.8 e o caminho manual do motor 2.0.2 (testado mecanicamente), sem a recusa "3.0.0b1", que
  não existe no código. CI com actions fixadas por SHA; `CITATION.cff`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` e
  `SECURITY.md`.

## 1.0.0 — 17/11/2026

Primeira versão publicada. Reúne todo o trabalho das versões de desenvolvimento 3.0.0a1, 3.0.0b1, 3.0.0b2 e
3.0.0rc1 (listadas abaixo, nunca publicadas). O código é o da 3.0.0rc1 (`8574dea`); só o número de versão e a
documentação mudam. A numeração recomeça em 1.0.0 porque nenhuma versão anterior foi lançada: a 1.0.0 substitui as
pré-versões internas 3.0.0b* e 3.0.0rc1, cujas tags ficam como histórico. Pela PEP 440, 1.0.0 é menor que 3.0.0rc1:
um `pip install -U` a partir de um índice não troca a pré-versão pela 1.0.0. Instale a partir do clone da tag
(`python -m pip install -e .`, que troca a versão instalada; em caso de dúvida, acrescente `--force-reinstall`).

- README reescrito: curto, genérico (qualquer vírus e qualquer hospedeiro), com instalação, uso, saídas, erros
  comuns e o comando de entrega ao Gene-In conferidos contra o código e a execução.
- Texto corrigido (sem mudar código): códigos de saída do FASTQ truncado ou malformado, e o que a versão 2.31 do
  minimap2 muda para o filtro.

## 3.0.0rc1 — 16/11/2026

Candidata à versão 3.0.0: o código é o que se pretende lançar; a validação em dado real ainda falta (ver "Limitações"
no README). Reúne as correções da auditoria de 13/11/2026 (PR #52) e os ajustes do PR #53, que chegaram a ser
numerados 3.0.0b3 sem tag. Não muda limiares científicos.

- `RESUMO.txt`: a frase que compara o pico do megahit com a memória prevista só aparece quando o MEGAHIT rodou.
- Portão de disco: o temporário da conferência dos pares (8 bytes por par, apagado antes de criar a saída) está
  documentado como coberto pela previsão, com teste do pior caso; a previsão não mudou.
- README: a versão a fixar passa a ser a tag `genein-builder-3.0.0rc1`.
- `run`: `--hospedeiro` e `--contaminantes` recusam, antes de criar a saída, o arquivo que não é índice do minimap2
  (um FASTA no lugar do `.mmi`) e o índice feito com outro preset que não `-x sr` (w=11, k=21). Antes, um FASTA era
  indexado pelo minimap2 a cada execução, com o `-I` padrão, e o portão de memória media o FASTA.
- Separação dos não montados: linha de PAF com coluna inválida não conta como alinhamento, em vez de parar com
  `ValueError` sem mensagem.
- Refatoração sem mudança de saída: `pipeline.executar` e `resumo.texto` divididos em funções curtas; um só laço
  percorre R1 e R2 em par (`fastq.pares`); função sem uso apagada.

- Portão de memória do filtro antes de criar a saída: recusa o índice que sozinho é maior que a memória disponível e
  avisa quando a estimativa do pico do minimap2 (1,4 × `.mmi` + 2 GB, envoltória de seis medidas) passa do
  disponível. Fica no manifesto, no `resumo.json` (`memoria.portao_filtro`) e no `RESUMO.txt`.
- A conferência dos pares (emparelhamento e nome repetido) roda sempre antes de criar a saída, com ou sem filtro, e
  não cresce com a entrada (assinaturas de 8 bytes em arquivos temporários). Custa uma leitura a mais de R1/R2 quando
  há filtro.
- `RESUMO.txt` e `resumo.json`: pico de memória por programa externo (`pico_por_ferramenta_kb`) no lugar de
  `pico_maior_processo_externo_kb` e `pico_maior_processo_externo_ate_etapa_kb`.
- Filtro: o erro de leitura (FASTQ fora de par, PAF inválido) aparece no lugar do `minimap2 terminou com código -13`
  que ele causa.
- `indice`: recusa parte com mais de 8 bilhões de bases, diz quantas `--partes` usar e passa `-I 8G` ao minimap2.
  Que o filtro falha com índice partido pelo minimap2 é inferência, não foi testado.
- Saída (`run -o` e `indice -o`): link simbólico numa pasta acima é aceito e resolvido; a saída em si continua
  tendo de ser nova e não pode ser link.
- README: a comparação com MEGAHIT padrão e metaSPAdes passa para o que ainda não foi avaliado.

## 3.0.0b2 — 12/11/2026

Correções do beta 3.0.0b1 e ajuste da regra auxiliar do filtro. Medidas no corpo dos commits e do PR, não no README.

- `indice` recusa FASTA sem sequência (código 2, nada é gravado) e `--partes` maior que o número de contigs (evita índice vazio).
- Nomes de par repetidos (depois de `nome_par`, inclusive comentário Illumina `1:N:0` / `2:N:0`) recusam com código 2. A conferência só do primeiro registro não basta.
- `STATUS: sem_registros` ganhou mensagem neutra (o filtro pode ter esvaziado a amostra); não cita mais o exemplo.
- `indice --preservar` confere disco antes de criar a pasta, avisa o número de janelas e que o tempo não foi calibrado, e grava `mascara.bed`.
- `resumo.json`: `montagem.min_contig` passa a ser 200; entra `min_fragmento=50`.
- O portão de memória da montagem também corre sem filtro (os pares são contados antes de criar a saída). A estimativa
  da montagem passa a ser um modelo calibrado (sobrecarga fixa + bytes por base, com folga); as medidas ficam no
  corpo do commit e do PR, não no README.
- Tradução de `expected at least one argument` (por exemplo, `--hospedeiro` sem valor).
- Filtro: o critério auxiliar (MAPQ ≥ 20, cobertura ≥ 60%, identidade ≥ 90%) deixa de remover o par quando só uma leitura alinha parcialmente e a outra não alinha. O critério principal (≥ 70% e ≥ 90%) não muda.
- Filtro: cada linha do PAF é atribuída a R1 ou R2 (sufixos internos /1 e /2 no mapeamento em par; secundários `tp:A:S` não contam como a outra ponta), inclusive com nomes Illumina iguais.
- Filtro: erro se a cópia para o minimap2 falha ou não envia todas as leituras (FASTQ `.gz` truncado não vaza como "não é hospedeiro"); as cópias temporárias ficam na pasta de saída, previstas no portão de disco.

## 3.0.0b1 — 12/11/2026

Beta do Builder 3. Qualidade científica avaliada só em simulação; resultados e limitações no README.

**Saída**
- Além dos contigs (≥ 200 pb), `fragmentos/fragmentos.fasta` e `.tsv` com tudo o que foi montado com ≥ 50 pb, e
  `fragmentos/fragmentos_restritos.*` para < 50 pb, com o rótulo `ESPECIFICIDADE_NAO_VALIDADA` (também no manifesto).
- Colunas dos fragmentos: `fragmento`, `comprimento`, `cobertura_kmers` (a que o MEGAHIT informa), `faixa` (e
  `restricao` nos restritos). A recontagem de k-mers e o Phred nas leituras (`n_kmers`, `cobertura_mediana`,
  `cobertura_media`, `phred_medio`, `phred_mediana`) saíram, com o módulo `medir.py`, o portão de memória da medição,
  as chaves `*_medicao_bytes` do `resumo.json` e a dependência NumPy.
- Pares não montados: o par só conta como montado quando as duas leituras alinham ponta a ponta (≥ 98% do
  comprimento, ≥ 95% de identidade) a `fragmentos.fasta`.
- `manifesto_execucao.json` gravado desde o início, com estado e `status`.
- Bloco `CONFERÊNCIA` no `RESUMO.txt` (pares de entrada = removidos + montados + não montados; registros do MEGAHIT =
  fragmentos + restritos); a execução para se a contagem de pares divergir entre o filtro e a separação. O resumo
  informa o volume produzido, sem julgar a montagem.

**Filtro e montagem**
- Filtro com alinhamento base a base (`minimap2 -c`): o par sai com ≥ 70% do comprimento e ≥ 90% de identidade, ou
  ≥ 60% do comprimento com MAPQ ≥ 20. Em 1.000.000 de pares simulados com hospedeiro humano, resultado idêntico ao do
  filtro anterior (999.000/1.000.000 removidos).
- `genein-builder indice --preservar VIRUS.fna` cria o índice de bactérias mascarado (janelas de 150 pb a cada 25 pb,
  repetindo até não sobrar alinhamento, teto de 10 rodadas); o que foi mascarado fica em `indices.json`. No cenário
  simulado `vlp`, os pares do fago que sobram do filtro passaram de 104/131 para 131/131, com a mesma remoção de
  bactérias (3.595/3.600).
- `--min-contig-len 1` fixo no MEGAHIT; a opção `--min-contig-len` saiu da CLI.
- FASTQ com minúsculas e códigos IUPAC é aceito sem alterar a sequência.

**Recursos**
- Disco: antes de criar a saída, o programa estima (estimativa conservadora e provisória) quanto a pasta pode ocupar
  e recusa (código 2) se não couber. Os intermediários do MEGAHIT só são apagados depois de produtos e relatórios
  gravados; numa falha, fica tudo.
- Memória: estimativa provisória da montagem depois do filtro (recusa com código 2) e mínimo operacional do MEGAHIT
  mesmo sem filtro. `--ignorar-memoria-montagem` monta apesar da recusa da estimativa e registra isso no resumo e no
  manifesto. O `-m` do MEGAHIT não limita todas as fases.
- `RESUMO.txt` e `resumo.json` (`recursos`) trazem disco e memória previstos ao lado do observado. A chave
  `pico_kb_ferramentas` saiu do `resumo.json`.

**Instalação, segurança e organização**
- Instalação do zero documentada (Miniforge com checksum); BLAST fora do ambiente beta; sem dependência Python.
  Lock com builds e hashes continua pendente.
- Caminhos passados ao MEGAHIT absolutos e em ASCII seguro; saídas e índices sempre novos e privados; escrita atômica
  e limpeza que não segue links.
- Terminal avisa `sem_registros` e cita os restritos; mensagens de ajuda e de erro em português.
- Evidências, benchmarks, configurações e documentos de desenvolvimento ficam na branch `desenvolvimento`
  (base `4f8fde84a`); a árvore beta tem só programa, exemplos, testes e instruções.
- Histórico: caminhos pessoais ausentes da árvore atual continuam no commit
  53ad756e9dfe6b5be03d6afbd3d1193f3264f740, e há e-mails de autoria no histórico. Nada foi reescrito; isso exige
  decisão do dono.

## 3.0.0a1 — 10/11/2026

Programa novo: filtro em cascata (minimap2 2.28), montagem com MEGAHIT 1.2.9 (`--min-count 1`), pares não montados e
resumo legível. Substitui o v1 e o v2.
