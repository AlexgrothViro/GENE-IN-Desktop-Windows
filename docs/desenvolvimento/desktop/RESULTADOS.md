# Verificações da candidata desktop 0.1.3 — 05/11/2026

## Rodada atual: revisão da 0.1.2

15 testes Node e 26 Python aprovados, além de ShellCheck dos scripts desktop. Incluem stdin privado/EOF para ferramentas, watchdog com duas provas de ausência, compatibilidade HTTP com backend antigo, manifesto truncado, corrida de staging, fsync com falha, reconhecimento persistente de avisos, arquivamento de registros e backup real com alvo de symlink.

O pacote de teste Electron reproduziu uma falha real no carregamento file:// com os fuses restritos. A preparação passou a usar um protocolo próprio limitado a três arquivos. A repetição aprovou CSS/JS/preload, estado dos botões e exportação de diagnóstico pelo IPC real. Ainda não houve instalação NSIS. Captura de imagem indisponível no compositor desta estação foi registrada sem ser confundida com falha funcional.

A resposta por achado está em REVISAO_0_1_3.md. Os ensaios de painel/importação pelo Electron, compatibilidade real com 0.1.1, construção final e CI serão registrados após execução. Os registros da rodada 0.1.2 abaixo continuam como evidência histórica, com seus próprios commits e limites.

## Rodada anterior: 0.1.2

Estado: candidata de engenharia, com correções após a revisão independente da 0.1.1 (`4954fb4`). Não representa aceite do produto completo ou equivalência científica.

## Executado e registrado

| Verificação | Resultado e alcance | Evidência |
|---|---|---|
| Node | 13 testes aprovados: políticas, descoberta WSL, identidade de dependências, estado, autenticação e empacotamento TAR. | [node.txt](evidencias-0.1.2/node.txt) |
| Python | 17 testes aprovados, incluindo sessão HTTP, recuperação de importação após SIGKILL, manifesto já concluído, reconhecimento de avisos, canal stdin e cancelamento de grupo com neto sem atingir grupo alheio. | [python-shell-docs.txt](evidencias-0.1.2/python-shell-docs.txt) |
| Shell e documentação | ShellCheck dos scripts desktop sem avisos; três testes de links de documentação aprovados. | [python-shell-docs.txt](evidencias-0.1.2/python-shell-docs.txt) |
| Distribuição WSL realmente nova | Ubuntu Base 24.04.5, imagem com checksum fixado e marcador inserido antes da importação real. Preparação completa, 167 identidades Conda conferidas, pip check aprovado, `/home/genein` pertencente a genein e backend autenticado com HOME correto. | [fresh-distro.txt](evidencias-0.1.2/fresh-distro.txt) |
| Reinício da distribuição | Após fechamento normal do backend, somente a distribuição de teste foi terminada e aberta novamente. Remontagem e health aprovados; encerramento por EOF de stdin retornou código zero. | [fresh-distro.txt](evidencias-0.1.2/fresh-distro.txt) |
| Importação artificial | 544.320.000 bytes FASTQ, compressão nível 6, integridade conferida e nenhum staging restante. Não é um ensaio de dezenas de GB ou dados científicos. | [volume.txt](evidencias-0.1.2/volume.txt) |
| Inventário Linux | Pacotes de sistema efetivamente instalados na distribuição nova. O inventário não equivale a um lock reproduzível de apt nem a uma SBOM completa. | [system-packages.tsv](evidencias-0.1.2/system-packages.tsv) |

O primeiro ensaio em uma outra distribuição nova encontrou falha fatal do Python ao encerrar com uma thread bloqueada no leitor bufferizado de stdin. Seu [log foi preservado](evidencias-0.1.2/primeiro-ensaio-falhou.txt); os rótulos PASS emitidos por aquela primeira versão do verificador não constituem aceite. O leitor passou a usar `os.read`, o verificador passou a exigir código de saída zero e todo o percurso foi repetido em outra distribuição nova. O log `fresh-distro.txt` é a repetição aprovada.

Os ensaios completos de distribuição nova foram feitos no código `57212c8965fa7476ccae48055f272f1ad457f8b0`. Os testes de grupo com neto e o detalhe do aviso de recuperação foram acrescentados depois; os logs unitários já incluem essas alterações. O recibo externo `CANDIDATO.json` identifica o commit exato do instalador entregue, seus bytes e SHA-256. Construções finais executam conferência de todos os arquivos de código distribuídos, fonte, recursos externos e fuses do Electron; a identidade científica permanece em `desktop/BASE.json`.

## Como repetir

- `npm --prefix desktop test`
- Em Linux: `python3 -W error::ResourceWarning -m unittest discover -s desktop/tests -p 'test_*.py' -v`
- Em Linux: `shellcheck --severity=warning desktop/linux/*.sh`
- Em Linux: `python3 -m pytest scripts/tests/test_repository_links.py -q`
- Em Linux: `python3 desktop/scripts/verify-volume.py` (dados artificiais; veja opções no script).
- Em Windows com WSL2: `npm --prefix desktop run prepare:source` e `node desktop/scripts/verify-fresh.cjs`. **Esse ensaio cria e preserva uma distribuição dedicada de teste e consome espaço/rede.** `--reuse` usa o perfil gravado em `desktop/generated/fresh-state.json`, confere reutilização das dependências e repete abertura/reinício/EOF.
- `npm --prefix desktop run dist` exige árvore Git limpa e gera recibo junto do instalador.

## Limites e aceites pendentes

Este computador já possuía WSL2. Uma distribuição nova não comprova habilitação do WSL num Windows limpo. Permanecem pendentes instalação NSIS e uso visual do aplicativo instalado, UAC/reinicialização do Windows/retomada, UAC negado e ambientes institucionais. Windows 11 x64 é a decisão técnica de suporte desta candidata; Windows 10 e ARM não foram validados.

Os testes automatizados de grupos e SIGKILL não comprovam todas as combinações de queda de Electron, backend, wsl.exe, suspensão física ou reinício da máquina. Também não foram aprovados disco cheio, OneDrive, unidade removível, proxy/VPN ou importação de dezenas de GB. O ensaio com 544 MB usa dados repetitivos e compressíveis.

Backup exportável existe, com bancos opcionais; restauração, rollback de schemas e remoção segura da distribuição não estão implementados como percursos completos. Catálogo/gestão unificada de bancos, assinatura, SBOM completa e rastreabilidade desktop em todas as saídas continuam necessários para o produto completo.

Não foram executadas análises biológicas nem aprovados todos os percursos de análise/lote/filogenia/bancos/exportação ou a equivalência científica. Fonte científica em `src/`, `scripts/`, `config/` e locks continua preservada em relação à base; adaptadores e testes novos ficam em `desktop/`.
