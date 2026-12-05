<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/gene-in-logo-light.png">
    <img src="assets/gene-in-logo-dark.png" alt="Gene-In" width="420">
  </picture>
</p>

<h3 align="center">Gene-In Desktop</h3>

<p align="center">
  Recuperação de sequências virais candidatas a partir de leituras de sequenciamento, no Windows, sem linha de comando.
</p>

<p align="center">
  <a href="https://github.com/AlexgrothViro/Gene-In-Desktop/releases/latest"><img src="https://img.shields.io/badge/Baixar-Windows%2011%20x64-2ea44f?style=for-the-badge&logo=windows" alt="Baixar para Windows"></a>
</p>

<p align="center">
  <a href="https://github.com/AlexgrothViro/Gene-In-Desktop/releases"><img src="https://img.shields.io/github/v/release/AlexgrothViro/Gene-In-Desktop?include_prereleases&label=vers%C3%A3o" alt="Versão"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-GPL--3.0--or--later-blue" alt="Licença GPL-3.0-or-later"></a>
  <img src="https://img.shields.io/badge/uso-pesquisa-orange" alt="Uso em pesquisa">
</p>

<p align="center">
  <a href="README.en.md">English</a> ·
  <a href="docs/instalacao.md">Instalação</a> ·
  <a href="docs/resultados.md">Como ler o resultado</a> ·
  <a href="docs/solucao-de-problemas.md">Problemas</a> ·
  <a href="#como-citar">Citação</a>
</p>

---

> [!IMPORTANT]
> **Versão beta, para uso em pesquisa.** O Gene-In Desktop organiza sequências candidatas para **revisão por um especialista**. Ele não faz diagnóstico clínico e não confirma origem nem espécie. Até agora foi avaliado apenas com dados sintéticos: sensibilidade e especificidade em amostras reais ainda não foram medidas. Veja [o que já foi validado](docs/validacao.md).

<!-- CAPTURA: substituir pela tela da 0.2.0 instalada (tela de ambiente ou painel com um resultado). Largura sugerida: 900 px. -->
<p align="center">
  <img src="assets/tela-principal.png" alt="Tela do Gene-In Desktop" width="820">
</p>

## O que ele faz

Você escolhe os arquivos FASTQ de uma amostra e um banco de referências virais. O Gene-In Desktop:

1. faz o **controle de qualidade** das leituras (fastp);
2. remove, se você quiser, as leituras do **hospedeiro** (Bowtie2);
3. **monta** as leituras (Velvet, SPAdes, metaSPAdes, combinação MULTI ou o montador opcional Gene-In Builder);
4. **recupera fragmentos curtos, de 20 a 100 pb**, que a montagem costuma perder;
5. compara tudo com o banco escolhido (**BLAST**);
6. entrega um **relatório de evidência** por candidato, com as sequências prontas para exportar.

Tudo roda no seu computador. As amostras não saem da máquina. A internet só é usada para preparar o ambiente e baixar referências do NCBI.

## Instalação

### Requisitos

| Requisito | Detalhe |
|---|---|
| **Sistema** | Windows 11 x64 (build 22000 ou posterior) |
| **Memória** | 16 GB de RAM recomendados (8 GB servem para amostras pequenas) |
| **Disco** | Pelo menos 12 GB livres para o ambiente. Bancos e análises precisam de mais: para uma amostra de 300 mil pares de leituras, deixe cerca de 45 GB |
| **Internet** | Na primeira preparação e para baixar bancos |

Você **não** precisa instalar Linux, Python, Conda nem criar conta no WSL. O aplicativo cria e administra o próprio ambiente. Outras distribuições WSL que você já tenha (Ubuntu, Debian…) não são alteradas.

### Passo a passo

1. Baixe `Gene-In-Desktop-<versão>-Windows-x64.exe` na [página de versões](https://github.com/AlexgrothViro/Gene-In-Desktop/releases/latest).
2. Execute o instalador. O instalador ainda **não tem assinatura digital**, por isso o Windows pode mostrar o aviso "editor desconhecido". Para executar mesmo assim, clique em **Mais informações → Executar assim mesmo**.
3. Abra **Gene-In Desktop** pelo menu Iniciar e clique no botão que a tela indicar:
   - **Habilitar WSL no Windows**, se o WSL ainda não estiver ativo. Aceite o pedido de administrador, reinicie se o Windows pedir e abra o aplicativo de novo;
   - **Preparar / reparar Gene-In Desktop**, para criar o ambiente. Na primeira vez, isso baixa as ferramentas e pode demorar;
   - **Abrir Gene-In**, quando o ambiente estiver pronto.

<details>
<summary><b>Conferir a integridade do instalador (opcional)</b></summary>

Cada versão publica um arquivo `SHA256SUMS.txt`. No PowerShell, na pasta do download:

```powershell
Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-0.2.0-Windows-x64.exe
```

O valor exibido deve ser igual ao do `SHA256SUMS.txt` da mesma versão.
</details>

Mais detalhes, incluindo onde ficam os dados e como mudar o limite de memória do WSL, estão no [guia de instalação](docs/instalacao.md).

## Primeira análise

1. **Banco.** Em **Nova análise → Banco viral**, escolha um perfil pronto ou **Outro vírus — query NCBI** e clique em **Preparar banco selecionado**. O instalador não traz bancos: as referências são baixadas do NCBI.
2. **Amostra.** Selecione os arquivos FASTQ da amostra. Para arquivos grandes, use **Gene-In → Ambiente e importação**.
3. **Configuração.** Escolha o montador. Se tiver os arquivos necessários, ligue o **painel competitivo** e o **remapeamento** em *Verificações adicionais*: são eles que permitem os níveis mais altos de evidência ([como usar](docs/decoy-e-remapeamento.md)).
4. **Resultado.** Confira o estado da amostra, os avisos e o nível de evidência de cada candidato. Depois, exporte as sequências e a proveniência.

## Como ler o resultado

Cada candidato recebe um nível de evidência. Os três primeiros são cumulativos: cada um exige o anterior. O quarto depende apenas de um registro feito por você:

| Nível | O que significa |
|---|---|
| **Sinal por similaridade** | A sequência se parece com uma referência do banco. Sozinho, isso **não basta**: em fragmentos curtos, acontece por acaso até em amostras sem o vírus |
| **Atribuído à referência** | Num painel com referências concorrentes (hospedeiro, contaminantes, vírus próximos), a referência do alvo venceu, sem empate |
| **Suportado por leituras** | Além disso, o remapeamento encontrou leituras independentes da amostra no mesmo trecho (pelo menos 2 moléculas e 2 posições de início distintas) |
| **Confirmação externa registrada** | Você registrou um ensaio de laboratório (PCR, sequenciamento). O Gene-In guarda o registro, mas não verifica o ensaio |

Sem o painel competitivo e o remapeamento, todos os candidatos ficam no primeiro nível. Uma amostra analisada sem controle negativo aprovado fica marcada **para revisão**. A ausência de candidatos não prova que o vírus esteja ausente.

Arquivos gerados: `candidate_sequences.fa`, `candidate_summary.tsv`, `evidence_report.md` e outros ([o que é cada um](docs/resultados.md)).

## Documentação

| Para | Leia |
|---|---|
| Instalar, atualizar, fazer backup e desinstalar | [Instalação](docs/instalacao.md) |
| Bancos de referência e hospedeiro | [Bancos](docs/bancos.md) |
| Painel competitivo e remapeamento | [Verificações adicionais](docs/decoy-e-remapeamento.md) |
| Montador opcional Gene-In Builder | [Montador Builder](docs/montador-builder.md) |
| Entender cada arquivo e cada estado | [Resultados](docs/resultados.md) |
| O que já foi e o que ainda não foi validado | [Validação](docs/validacao.md) |
| Algo deu errado | [Solução de problemas](docs/solucao-de-problemas.md) |

## Atualizar e desinstalar

Para atualizar, instale a versão nova por cima da anterior. Seus bancos, amostras e resultados são mantidos.

Ao desinstalar pelo Windows, o aplicativo é removido, mas o ambiente e os dados ficam preservados. Para apagá-los, veja [Instalação → Remoção completa](docs/instalacao.md#remoção-completa).

## Problemas e sugestões

- **Erro ou comportamento inesperado:** abra uma [issue](https://github.com/AlexgrothViro/Gene-In-Desktop/issues). Na tela de ambiente, use **Salvar diagnóstico** e anexe o arquivo. Não anexe amostras que você não possa compartilhar.
- **Falha de segurança:** não abra uma issue pública. Siga a [política de segurança](SECURITY.md).

## Como citar

Se usar o Gene-In Desktop num trabalho, cite **a versão do aplicativo**, os bancos usados (fonte, versão e data) e os parâmetros da análise. O relatório de cada análise traz esses dados no bloco `build_identity`. O formato de citação está em [CITATION.cff](CITATION.cff). Pelo botão **Cite this repository**, o GitHub gera a citação em APA ou BibTeX.

O Gene-In Desktop usa um motor próprio, derivado do [Gene-In](https://github.com/AlexgrothViro/Gene-In) 2.1.0. Por isso, cite o Desktop, e não o motor público.

## Licença

Software livre sob a [GNU GPL v3.0 ou posterior](LICENSE). O código-fonte de cada versão acompanha a versão correspondente na [página de versões](https://github.com/AlexgrothViro/Gene-In-Desktop/releases). Componentes de terceiros mantêm as próprias licenças: veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Bancos e sequências de referência têm os termos das suas fontes.

<p align="center"><sub>Desenvolvido por Alexsander Groth · <a href="https://orcid.org/0009-0000-3766-6293">ORCID</a></sub></p>
