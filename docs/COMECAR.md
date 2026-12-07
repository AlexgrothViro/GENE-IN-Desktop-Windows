# Começar — Gene-In Desktop 0.2.0

**Candidata · ainda não publicada.** Aguarde o instalador oficial e o arquivo `SHA256SUMS.txt` da mesma entrega. O aceite em VM Windows com o instalador final está pendente para instalação limpa e para atualização com preservação de dados.

[Voltar ao README](../README.md) · [Guia do Desktop](desktop/LEIA-ME.md) · [Estado da validação](validacao.md)

## 1. Antes de instalar

- Use Windows 11 x64 (build `22000` ou posterior), com virtualização habilitada e internet para a primeira preparação. O aplicativo prevê habilitação do WSL2 se estiver ausente.
- Deixe pelo menos **4 GB livres** para iniciar. A preparação emite aviso abaixo de **12 GB**. Para amostras maiores e bancos de referência, reserve cerca de **45 GB**.
- Recomenda-se **16 GB de RAM** no Windows. A montagem exige **2 GiB livres** no WSL2.

## 2. Instalar quando a entrega estiver disponível

1. Obtenha o `.exe` e o `SHA256SUMS.txt` da mesma entrega. No PowerShell, use `Get-FileHash -Algorithm SHA256` seguido do caminho do `.exe`. Execute o instalador somente se o hash calculado coincidir com o registrado no manifesto oficial.
2. Conclua a instalação e abra **Gene-In Desktop** pelo menu Iniciar. Aguarde a janela **Gene-In — Preparação**.
3. Se precisar trocar o disco dos dados antes da primeira preparação, clique em **Local dos dados…** e selecione uma pasta local gravável.

## 3. Fazer a primeira verificação

1. Confira a versão exibida na tela de preparação. Siga o botão indicado pela interface:
   - Com WSL disponível, clique em **Preparar / reparar Gene-In Desktop**. É preciso internet na primeira preparação.
   - Com WSL ausente, clique em **Habilitar WSL no Windows**, autorize se solicitado e retome pelo menu Iniciar se o Windows pedir reinicialização.
   - Em caso de falha de serviço, acesso ou virtualização, corrija o requisito e use **Verificar novamente** ou **Salvar diagnóstico**.
2. Quando o ambiente estiver preparado, clique em **Abrir Gene-In** e confirme que a tela inicial abre. Sem baixar bancos ou iniciar análises, encerre em **Encerrar painel**.

Essa verificação cobre a abertura e a preparação. Os registros de software e de VM Windows estão descritos no [estado da validação](validacao.md).

## 4. Resolver problemas

- **O Windows alerta sobre editor desconhecido.** Confira a identidade do fornecedor da entrega e compare o SHA-256 como indicado acima antes de executar.
- **O WSL já existe, mas a tela pede habilitação.** No PowerShell da mesma conta, execute `wsl --list --verbose`. Se responder sem erro, inclusive com lista vazia, use **Verificar novamente**. Se persistir, use **Salvar diagnóstico**.
- **A preparação é recusada por espaço ou pasta inválida.** Libere espaço no volume selecionado. Em **Local dos dados…**, escolha uma pasta local gravável. A opção recusa pastas de rede.
- **O painel está ocupado.** Aguarde o trabalho ou use as opções da interface de encerramento. O [Guia do Desktop](desktop/LEIA-ME.md) descreve diagnóstico, backup, atualização e recuperação.
