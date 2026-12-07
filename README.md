# Gene-In Desktop — análise metagenômica viral no Windows

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/produto-desktop-dark.svg">
  <img alt="Desktop Windows · v0.2.0" src="docs/assets/produto-desktop-light.svg">
</picture>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/status-candidata-dark.svg">
  <img alt="Candidata · ainda não publicada" src="docs/assets/status-candidata-light.svg">
</picture>

Aplicativo Windows que instala e executa o motor embutido do [Gene-In](https://github.com/AlexgrothViro/Gene-In) (`2.1.0+desktop.0.2.0`) em uma distribuição WSL2 própria para recuperar sequências virais candidatas e organizá-las para revisão humana, no qual a recuperação de fragmentos de **20–100 pb** é complementar à montagem.

[English](README.en.md) · [Começar](docs/COMECAR.md) · [Documentação](docs/README.md) · [Estilo visual](docs/ESTILO.md)

## Status da versão

**Candidata · ainda não publicada** (`Gene-In Desktop 0.2.0`, motor embutido `2.1.0+desktop.0.2.0`).

- **Disponibilidade do instalador:** o download do instalador verificável deste commit final **ainda não está disponível** (nenhuma release publicada e nenhum binário assinado).
- **O que foi testado em software:** empacotamento, integridade de recibos e interface de preparação com dados fictícios (motor analítico desativado) passaram nos testes automatizados do projeto.
- **O que ainda falta (evidência de instalação e científica):** o aceite de instalação limpa e de atualização preservando dados em máquina virtual (VM) Windows com este instalador **está pendente** (o teste anterior em VM Windows foi feito apenas na versão de desenvolvimento `0.1.7`); em amostras biológicas reais, sensibilidade e especificidade **não foram medidas**.

## Começar

**[Começar: instalar, preparar o ambiente e verificar se abriu →](docs/COMECAR.md)**

Este guia segue um caminho único: instalador Windows (`.exe`) → menu Iniciar → preparação do ambiente próprio → abertura da interface. Os detalhes de atualização, backup, diagnóstico e limites estão em [Guia do Desktop](docs/desktop/LEIA-ME.md).

## Requisitos

- **Sistema:** Windows 11 x64 (build `22000` ou posterior) com virtualização habilitada e acesso à internet na primeira preparação (outros ambientes WSL existentes no computador não são alterados).
- **Espaço em disco:** mínimo de **4 GB livres** para iniciar a primeira preparação (aviso abaixo de **12 GB**; deixe cerca de **45 GB livres** para amostras maiores e bancos de referência).
- **Memória:** o WSL2 recebe por padrão metade da RAM do Windows e a montagem exige ao menos **2 GiB livres** dentro dele; recomendam-se **16 GB de RAM** no Windows (`8 GB` atende apenas testes pequenos).

## Limitações

- **Sem uso clínico:** resultados apoiam revisão humana; similaridade de sequência, sozinha, **não confirma origem, espécie ou diagnóstico clínico**.
- **Validação científica:** testes anteriores utilizaram apenas sequências sintéticas e dados fictícios; desempenho diagnóstico em amostras biológicas reais permanece não medido ([estado da validação](docs/validacao.md)).
- **Bancos de referência:** o instalador não acompanha bancos prontos; o preparo de bancos baixa sequências do NCBI mediante internet e espaço livre.
- **Instalador Windows:** o pacote previsto não possui assinatura Authenticode (o Windows exibirá aviso de editor desconhecido) e a entrega final ainda aguarda geração verificável e aceite em VM.

## Licença e citação

Distribuído sob a licença **GNU General Public License v3.0 ou posterior** ([LICENSE](LICENSE)). Componentes de terceiros mantêm suas próprias licenças, incluindo o montador opcional Gene-In Builder (MIT) descrito em [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Para citar esta candidata em documentação técnica, use a versão do Desktop (`0.2.0`) e o commit exato gravado no laudo (`build_identity.desktop`), nunca o commit isolado do motor público. Metadados em [CITATION.cff](CITATION.cff) e instruções em [docs/citacao.md](docs/citacao.md) (ainda sem DOI nem data de publicação confirmada).
