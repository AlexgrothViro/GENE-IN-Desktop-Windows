# Gene-In Builder 1.0.2

Recebe leituras Illumina **pareadas** de uma amostra, tira as que vêm do hospedeiro e de
contaminantes, monta o que sobra (com o MEGAHIT) e entrega os contigs, os fragmentos curtos e os
pares que não montaram. Essas sequências servem de entrada para um programa que organiza candidatos
virais para revisão, como o Gene-In. Serve para qualquer vírus e qualquer hospedeiro: você escolhe o genoma a remover.
Foi pensado para amostras com pouco vírus.

**O que ele não faz:** não identifica vírus, não classifica e não faz diagnóstico. Também não
corta adaptadores nem filtra qualidade: faça isso antes, com o fastp, por exemplo.

## Requisitos

- Linux x86_64 ou Windows com WSL2 (execute os comandos no terminal Linux do WSL2; o Python nativo do Windows exibe o aviso de plataforma). No WSL, a máquina Linux recebe por padrão metade da RAM do
  Windows (`memory=` no `.wslconfig` muda isso).
- Memória: a montagem exige pelo menos **1,25 GB disponíveis** (o mínimo operacional do MEGAHIT é
  1 GB e 20% ficam reservados); o filtro precisa de cerca de 1,4 × o tamanho do índice + 2 GB; o
  `indice` precisa de cerca de 7 bytes por base da maior parte + 200 MB (um genoma de 3 Gb numa parte
  só pede ~21 GB; com `--partes 4`, ~5,5 GB). Os portões recusam antes de começar quando não cabe.
- Disco: prefira o disco do Linux a `/mnt/c`. O `run` confere o espaço antes de criar a saída. O
  [teste de 20 milhões de pares](exemplos/teste_20M.md) traz estimativas **não medidas** (cerca de
  100–120 GB de saída) e não é para um PC comum.
- `git` e conda (Miniforge) ou mamba.
- minimap2 **2.28** e MEGAHIT **1.2.9**. O `environment.yml` instala os dois, e o programa
  recusa outras versões.
- Python 3.11. Não há outras dependências Python.

## Instalação

```bash
git clone --branch genein-builder-1.0.2 https://github.com/AlexgrothViro/genein-builder.git
cd genein-builder
conda env create -f environment.yml      # ou: mamba env create -f environment.yml
conda activate genein-builder
python -m pip install -e .                 # -e: o manifesto registra o commit usado
genein-builder --version                 # deve mostrar: genein-builder 1.0.2
```

Um `venv` sozinho não basta, porque o minimap2 e o MEGAHIT precisam estar no `PATH`. Se você
ainda não tem conda, instale o [Miniforge](https://github.com/conda-forge/miniforge). O
`micromamba` também serve: `micromamba create -f environment.yml` e
`micromamba activate genein-builder`.

## Uso

### Exemplo mínimo (sem filtro, com os dados de exemplo)

```bash
genein-builder run -1 exemplos/pcv2_pequeno/R1.fq.gz -2 exemplos/pcv2_pequeno/R2.fq.gz -o /tmp/exemplo_saida
```

O comando termina com `Pronto (STATUS: ok)` e o caminho do `RESUMO.txt`.

Nos exemplos a seguir, `R1.fq.gz`, `R2.fq.gz`, `hospedeiro.fna.gz`, `bacterias.fna.gz` e
`virus.fna.gz` são **arquivos seus**: troque pelos nomes reais. Eles não vêm no repositório.

### Com filtro de hospedeiro

Crie o índice do genoma do hospedeiro uma vez e use-o em todas as amostras:

```bash
genein-builder indice --fasta hospedeiro.fna.gz -o indices/hospedeiro -t 4
genein-builder run -1 R1.fq.gz -2 R2.fq.gz -o saida --hospedeiro indices/hospedeiro -t 4
```

- Em genoma grande (mamífero), use `--partes 4` no `indice` para gastar menos memória.
- `--hospedeiro` é o genoma do hospedeiro, nunca uma referência viral.
- O `run` aceita a pasta criada pelo `indice` ou arquivos `.mmi` feitos com `minimap2 -x sr`.
  Ele recusa um FASTA no lugar do índice.

### Fezes, swab e outras amostras com muitas bactérias

Um índice de bactérias comum também remove os fagos. Para evitar isso, crie o índice com
`--preservar`, dando um FASTA dos vírus e fagos a manter (o RefSeq viral, por exemplo). O que
alinha a eles vira N antes de indexar:

```bash
genein-builder indice --fasta bacterias.fna.gz --preservar virus.fna.gz -o indices/bacterias -t 4
genein-builder run -1 R1.fq.gz -2 R2.fq.gz -o saida \
  --hospedeiro indices/hospedeiro --contaminantes indices/bacterias -t 4
```

A escolha das bactérias é sua: o Builder não traz banco nenhum.

### Opções

| Comando | Opção | Para que serve |
|---|---|---|
| `run` | `-1`, `-2` | FASTQ R1 e R2, `.gz` ou não, com os mesmos pares na mesma ordem |
| `run` | `-o` | pasta de saída **nova**; o programa não usa nem apaga uma pasta que já existe |
| `run` | `--hospedeiro`, `--contaminantes` | um ou mais índices a remover; sem eles, não há filtro |
| `run` | `--ignorar-memoria-montagem` | monta mesmo quando a estimativa de memória não cabe; fica anotado no resumo |
| `indice` | `--fasta`, `-o` | genoma em FASTA (`.gz` ou não) e pasta nova do índice |
| `indice` | `--partes N` | divide o índice em N partes, para usar menos memória |
| `indice` | `--preservar` | FASTA de vírus e fagos que o índice não deve remover |
| os dois | `-t N` | número de threads (padrão: 1) |
| os dois | `--minimap2` (e `--megahit` no `run`) | caminho do programa, se ele não estiver no `PATH` |

## Saídas

| Arquivo | O que é |
|---|---|
| `RESUMO.txt` | Leia primeiro. Traz o `STATUS`, quantos pares saíram em cada etapa, o que foi produzido e uma conferência de que nenhum par se perdeu. |
| `fragmentos/fragmentos.fasta` e `.tsv` | Tudo o que foi montado com 50 pb ou mais, contigs incluídos, com o comprimento e a cobertura. `cobertura_baixa = sim` marca a sequência que pode ter erro de sequenciamento. |
| `nao_montadas_R1.fq.gz`, `nao_montadas_R2.fq.gz` | Pares que passaram pelo filtro e não estão inteiros nos fragmentos. |
| `contigs.fasta` e `.tsv` | Só os montados com 200 pb ou mais (já estão dentro dos fragmentos). |
| `fragmentos/fragmentos_restritos.fasta` e `.tsv` | Montados com menos de 50 pb. A especificidade deles não foi validada: não misture com os fragmentos. |
| `filtradas_R1.fq.gz`, `filtradas_R2.fq.gz` | Todos os pares que sobraram do filtro (só existem quando há índice). |
| `manifesto_execucao.json`, `resumo.json` | O mesmo resumo para programas. Só `estado: concluido` no manifesto garante que a execução terminou. |
| `logs/`, `intermediarios/` | Mensagens e arquivos originais do minimap2 e do MEGAHIT. |

O `STATUS` pode ser `ok` (há contigs), `so_fragmentos` (só sequências menores que 200 pb) ou
`sem_registros` (nada montado). `sem_registros` não quer dizer que não há vírus: confira se o
índice é o certo para a amostra, porque o filtro pode ter removido tudo.

### Entrega ao Gene-In

- **Gene-In Desktop 0.1.8:** o Builder é um montador opcional do aplicativo; escolha
  **Gene-In Builder (opcional)** na configuração da análise. Os `fragmentos_restritos` ficam de
  fora das consultas por padrão.
- **Motor Gene-In 2.0.2** ([repositório](https://github.com/AlexgrothViro/Gene-In)): passe a pasta de
  saída inteira com `--builder-dir`, de dentro da pasta do Gene-In:

```bash
bash bundle/run.sh genein run --sample AMOSTRA --builder-dir /caminho/da/saida_do_builder \
  --blast-db /bancos/painel --output-root /resultados/amostra_builder --evidence-v2 --threads 2
```

O motor 2.1.0 aceita saídas das versões 1.0.0, 1.0.1 e 1.0.2, confere os produtos e os hashes declarados e grava um
recibo da importação. Contigs, fragmentos e leituras não montadas entram como consultas; as não
montadas entram inteiras a partir de 20 pb, como no Desktop, e acima de 250.000 nenhuma é coletada
(aviso `UNASSEMBLED_READS_ABOVE_LIMIT`). Os `fragmentos_restritos` são contados, não buscados.
Conferido com o `pcv2_pequeno` (14 contigs com hit) e com ele mais 10 pares que o MEGAHIT não monta
(as 20 leituras de 150 pb entram e alinham); não houve teste com dados reais.
Se o Gene-In identifica mais com a saída do Builder do que sem ela não foi medido.

## Erros comuns

O programa sai com código `0` quando termina (isso não diz se há vírus), `2` quando recusa uma
opção, a entrada, o disco ou a memória, e `1` quando uma etapa falha. O FASTQ truncado ou com
registro malformado depois do primeiro sai com código `1`; só o problema no primeiro registro sai
com `2`. Os FASTQ são lidos inteiros antes de criar a saída, e com qualquer desses erros nada é
gravado. A exceção é a memória da montagem quando há filtro: ela só é conferida depois do filtro,
e a pasta de saída fica com `estado: falhou` no manifesto.

| Mensagem | O que fazer |
|---|---|
| `a saída ... já existe` | Escolha outra pasta em `-o`. |
| `MEGAHIT 1.2.9 não aceita este caminho com segurança` | Os caminhos dos FASTQ e da saída só podem ter letras sem acento, números e `/ . _ + -`. Tire espaços e acentos. |
| `R1 e R2 têm números diferentes de leituras` ou `fora de par` | R1 e R2 não são da mesma amostra, ou um arquivo está truncado. |
| `FASTQ truncado`, `FASTQ gzip truncado ou corrompido` ou `sequência com N pb e qualidade com M caracteres` | O arquivo está incompleto ou corrompido. Baixe ou copie de novo. |
| `-1 e -2 apontam para o mesmo arquivo` | Passe o R1 e o R2. |
| `não é um índice do minimap2 (.mmi)` ou `foi feito com w=... e k=...` | Crie o índice com `genein-builder indice` e passe a pasta. |
| `minimap2: é exigida a versão 2.28` (ou MEGAHIT 1.2.9) | Ative o ambiente `genein-builder` ou instale a versão pedida. |
| `o índice ... não confere com indices.json` | O índice foi cortado ou trocado depois de criado (por exemplo, numa cópia interrompida). Crie de novo com `genein-builder indice`. |
| `indices.json ... não tem a conferência de integridade` (aviso) | O índice é anterior à 1.0.1 e um arquivo cortado não seria percebido. Crie de novo quando puder. |
| `interrompido` (código 130) | Ctrl+C, SIGTERM ou terminal fechado: o MEGAHIT e o minimap2 foram encerrados e o manifesto fica `estado: interrompido`. Repita com uma pasta nova. |
| disco insuficiente | Use em `-o` um disco com mais espaço (no WSL, prefira o disco do Linux a `/mnt/c`). |
| memória insuficiente para o índice | Crie o índice com mais `--partes`. |
| memória insuficiente para a montagem | Use uma máquina com mais memória ou, por sua conta, `--ignorar-memoria-montagem`. |

## Limitações

- Até agora o programa só foi avaliado com dados simulados. Ainda não foi validado em amostras
  reais com resultado conhecido.
- Os limites do filtro e dos fragmentos são escolhas do programa, não validação biológica.
- Com `-t` maior que 1, o MEGAHIT pode montar sequências um pouco diferentes a cada execução.
- Só o minimap2 2.28 é aceito. A versão 2.31 mudou a escolha entre alinhamento primário e
  secundário, e o filtro usa essa marca (`tp:A`); o efeito disso no filtro não foi medido.
- As estimativas de disco e de memória são aproximadas, não limites garantidos.

## Testes

```bash
pytest -q
```

## Licença

O Builder usa a licença MIT ([LICENSE](LICENSE)). O minimap2 (MIT) e o MEGAHIT (GPL-3.0-or-later)
são chamados como programas externos e não vêm junto com o Builder. Referências: minimap2, Li 2018,
[10.1093/bioinformatics/bty191](https://doi.org/10.1093/bioinformatics/bty191); MEGAHIT, Li et al.
2015, [10.1093/bioinformatics/btv033](https://doi.org/10.1093/bioinformatics/btv033).
