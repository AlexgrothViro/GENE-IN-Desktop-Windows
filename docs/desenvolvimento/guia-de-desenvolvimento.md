# Desenvolvimento e testes

Use Linux/WSL e Python 3.11 ou superior. Para desenvolver somente a CLI e os contratos, um venv é suficiente:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install setuptools wheel
python -m pip install --no-build-isolation -e '.[dev]'
make test
```

`make test` executa a suíte de engenharia: pytest em `scripts/tests` e em `tests/`, regressões shell, sintaxe Bash, compilação Python e testes JavaScript quando Node está disponível. No pacote instalado, o mesmo alvo é `bash bundle/run.sh test`. Essa execução continua no ZIP, que não traz a pasta `.git`: o teste que compara o checkout com `git rev-parse` é ignorado e o restante segue. Instale Node 18 ou superior do sistema para os testes da interface; o ambiente científico não inclui Node. Sem Node, essa etapa é registrada como não executada e as demais continuam. A integração contínua executa a instalação antes dos testes e inclui Node.

Os totais de testes variam entre versões. Os registros de cada execução devem identificar fonte, ambiente, comandos e resultado; veja a [nota da integração](memoria-e-disco.md). Testes e subtestes são contados à parte e não devem ser somados. Sete testes de filtro de hospedeiro em `scripts/tests` dependem de Bowtie2, samtools ou fastp, e os testes que executam BLAST+ de verdade são ignorados quando essas ferramentas não estão instaladas. No pacote sem `.git`, o teste que lê o commit do checkout também é ignorado.

Os testes da CLI deliberadamente removem `PYTHONPATH` e lançam o comando fora da fonte. Rodar pytest numa cópia sem instalar o pacote pode produzir `No module named genein`. O lançador da suíte confere se o pacote instalado corresponde à árvore atual e instala essa árvore em modo editável se necessário. Execute-o num ambiente destinado a esse checkout.

Para testar módulos diretamente após instalar:

```bash
python -m pytest -q tests scripts/tests --ignore=scripts/tests/test_validation_tracks.py
node --test dashboard/tests/js_modules.test.mjs
```

Para as verificações com ferramentas reais, use o ambiente científico fixado pelos locks (`environment.linux-64.explicit.txt` e `requirements.lock.txt`), o mesmo que o Desktop instala:

Execute a suíte operacional numa cópia obtida por `git clone`. Ela também verifica o módulo experimental de mapeamento direto, cuja proveniência exige um commit Git resolvível e registra alterações locais. Um ZIP sem `.git` continua adequado ao processamento canônico e à recuperação de fragmentos, mas não satisfaz esse requisito do experimento de mapeamento direto.

```bash
export GENEIN_TEST_ARTIFACT_ROOT=/resultados/verificacao_genein
bash bundle/run.sh test-operational
python scripts/tests/verify_fragment_recovery_real.py \
  --artifact-root "$GENEIN_TEST_ARTIFACT_ROOT/fragmentos"
```

O segundo comando Python deve ser executado com o ambiente científico no PATH, incluindo o Python e os montadores desse ambiente. O wrapper `bundle/run.sh` aplica esse ambiente apenas ao comando que lança. Alternativamente, execute o Python pelo micromamba no prefixo instalado.

Código de saída 77 significa ferramenta operacional ausente e teste não executado. Falha de um teste realmente executado permanece `FAIL`, inclusive na trilha `all-safe`; ferramenta ausente não conta como teste aprovado. Guarde logs, versões e artefatos. Verificação funcional sintética e passagem de testes não estimam desempenho biológico ou superioridade.

Na preparação desta distribuição, use somente `all-safe` ou suas trilhas de engenharia, sintética, competitiva e operacional. O arquivo excluído importa módulos de otimização científica e não faz parte dessa verificação. Não execute essas trilhas experimentais como etapa de instalação ou lançamento.

O instalador Windows é gerado em `desktop/` com `npm ci` e `npm run dist`, a partir de um commit limpo; veja o [guia do Desktop](#desenvolvimento-e-pacote). Bancos, dados, configurações locais e caches não entram no pacote. A distribuição ZIP da edição manual é gerada no repositório original.

Mudanças devem identificar produtores e consumidores dos contratos, preservar saídas anteriores e usar verificações que cubram os modos de falha envolvidos. Evite alterar parâmetros científicos para fazer os testes ou um benchmark produzir resultado favorável.

## Desenvolvimento e pacote

Em desktop/: npm ci, npm test, npm run dist. O instalador NSIS é gerado em desktop/dist/ com o recibo CANDIDATO.json, o manifesto ASSETS.json e o arquivo SHA256SUMS.txt para conferência independente do instalador. npm start usa o arquivo preparado por npm run prepare:source.

O arquivo fonte do motor inclui diretórios e arquivos explicitamente enumerados. O `CITATION.cff`, o `CHANGELOG.md` e o `README.en.md` da raiz estão disponíveis na fonte Git, fora do arquivo fonte embutido. Não inclui `.git`, amostras, resultados, ambientes ou registros internos de desenvolvimento. Licença original e avisos de terceiros permanecem na árvore. O pacote baixa as ferramentas de suas fontes configuradas; não inclui bancos biológicos.
