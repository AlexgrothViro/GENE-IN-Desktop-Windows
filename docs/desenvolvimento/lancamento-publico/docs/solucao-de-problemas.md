# Solução de problemas

[README](../README.md) · [Instalação](instalacao.md)

## Instalação e ambiente

| Sintoma | O que fazer |
|---|---|
| O Windows avisa "editor desconhecido" | O instalador ainda não tem assinatura digital. Confira o hash ([como](instalacao.md#instalar)) e clique em **Mais informações → Executar assim mesmo** |
| "Esta candidata requer Windows 11 x64" | O Windows é anterior ao build 22000. Esta versão não suporta Windows 10 |
| A tela pede **Habilitar WSL no Windows**, mas o WSL já existe | No PowerShell, rode `wsl --list --verbose`. Se a lista aparecer, mesmo vazia, o WSL está disponível: clique em **Verificar novamente**. Se a tela continuar pedindo, clique em **Salvar diagnóstico** e [abra uma issue](https://github.com/AlexgrothViro/Gene-In-Desktop/issues) com o arquivo e a saída do comando |
| Erro de virtualização | Ative a virtualização (Intel VT-x ou AMD-V) na BIOS/UEFI do computador e reinicie |
| A preparação recusa por falta de espaço | Libere espaço no disco dos dados. São pelo menos 4 GB na primeira preparação, e o recomendado é 12 GB ou mais |
| A preparação falhou no meio | Clique de novo em **Preparar / reparar Gene-In Desktop**. A preparação é repetida, e uma versão anterior que já funcionava continua disponível. Depois, **Liberar espaço** remove a instalação que ficou pela metade |
| Erro de rede na preparação | Confira a conexão. Redes com proxy institucional ainda não foram testadas. Se for o seu caso, salve o diagnóstico e abra uma issue |
| O aplicativo não fecha | Há uma análise, preparação ou backup em andamento. Espere terminar ou cancele. Se o ambiente não responder, o aviso oferece **Encerrar mesmo assim**: os arquivos já gravados são mantidos, e o trabalho em andamento é cancelado cerca de 30 segundos depois |

## Análise

| Sintoma | O que fazer |
|---|---|
| Falta de memória na montagem | O WSL recebe metade da RAM por padrão, e a montagem precisa de pelo menos 2 GiB livres dentro dele. Feche outros programas ou [aumente o limite do WSL](instalacao.md#memória-do-wsl) |
| Falta de espaço durante a análise | Libere espaço no disco dos dados e repita a análise. Falha técnica não é resultado negativo |
| Banco rejeitado | O banco está incompleto ou foi alterado. Prepare-o de novo pelo painel. Não edite o manifesto |
| "Índice Bowtie2 incompleto" | Faltam arquivos do índice do hospedeiro, ou o prefixo não aponta para eles. Informe o prefixo sem `.1.bt2`. Os formatos `D:\...` e `/mnt/d/...` funcionam ([detalhes](bancos.md#como-ligar)) |
| O Builder não aparece ou falha | Instale-o pela tela de ambiente ([como](montador-builder.md#instalar)). Sem ele instalado, a opção falha de propósito |
| `UNASSEMBLED_READS_ABOVE_LIMIT` | Quase nada foi montado, o que costuma indicar muitas leituras do hospedeiro. Ligue o [filtro do hospedeiro](bancos.md#filtro-do-hospedeiro) |
| Candidato alinhado ao hospedeiro ou com empate | É esperado sem painel competitivo. Veja [verificações adicionais](decoy-e-remapeamento.md) |
| Muitos candidatos no nível "sinal por similaridade" | Também é esperado em fragmentos curtos. Veja [como ler o resultado](resultados.md) |

## Pedir ajuda

[Abra uma issue](https://github.com/AlexgrothViro/Gene-In-Desktop/issues) e informe:

- a versão do aplicativo e a versão do Windows;
- o que você fez, o que esperava e o que aconteceu;
- o arquivo de **Salvar diagnóstico**, da tela de ambiente.

Só anexe amostras se tiver autorização para compartilhá-las. Em geral, uma descrição do problema e o diagnóstico bastam.

Problemas de segurança vão pela [política de segurança](../SECURITY.md), e não por issue pública.
