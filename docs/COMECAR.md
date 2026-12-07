# Começar — Gene-In Desktop (`0.2.0`)

> **Status:** **Candidata · ainda não publicada.**  
> O download do instalador verificável deste commit final **ainda não está disponível**, e o aceite completo em máquina virtual (VM) Windows para a versão `0.2.0` está **pendente**. Siga este roteiro apenas quando o arquivo oficial `.exe` acompanhado de `SHA256SUMS.txt` estiver publicado.

Este guia descreve o **único percurso** de instalação do **Gene-In Desktop**: instalador Windows (`.exe`) → menu Iniciar → preparação do ambiente próprio → abertura da interface. Para entender limites, backup e atualização, veja também o [Guia completo do Desktop](desktop/LEIA-ME.md).

---

## 1. Requisitos e estado do que foi testado

| Item | O que precisa estar preparado no Windows | O que já foi verificado |
|---|---|---|
| **Sistema** | Windows 11 x64 (build `22000` ou posterior) com virtualização habilitada | Interface `Gene-In — Preparação` testada com dados fictícios (motor desligado) em testes automatizados |
| **WSL2** | Pode estar ausente (o app oferece habilitação) ou já presente (outras distros são preservadas) | Aceite em VM Windows limpa e em VM com WSL preexistente para a `0.2.0` segue **pendente** |
| **Internet** | Necessária na primeira preparação para baixar o rootfs Ubuntu Base e os pacotes fixados | Empacotamento NSIS e verificação de recibo testados em software (binário final ainda indisponível) |
| **Espaço em disco** | Mínimo **4 GB livres** (aviso abaixo de **12 GB**); ~**45 GB livres** para análises maiores | Checagem automática antes de baixar ou importar |
| **Memória** | Recomendados **16 GB de RAM** (`8 GB` apenas para cargas pequenas; montagem pede `>= 2 GiB` no WSL) | Ajuste manual via `%UserProfile%\.wslconfig` (`memory=`) |

---

## 2. Instalação (quando o instalador oficial estiver publicado)

1. Baixe `Gene-In-Desktop-0.2.0-Windows-x64.exe` junto com o arquivo `SHA256SUMS.txt` da mesma entrega.
2. Confira o hash SHA-256 antes de executar (o instalador não possui assinatura Authenticode, então o Windows poderá alertar *"editor desconhecido"*):

```powershell
Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-0.2.0-Windows-x64.exe
```

3. Execute o instalador e conclua a instalação padrão.
4. Abra **Gene-In Desktop** pelo menu Iniciar para exibir a janela **Gene-In — Preparação**.

---

## 3. Primeira verificação segura (sem análise biológica)

Esta verificação confirma apenas que o aplicativo abriu, reconheceu o estado do Windows/WSL2 e manteve o motor analítico desativado:

1. Na tela **Gene-In — Preparação**, confira o texto da versão exibido no rodapé da janela.
2. *(Opcional antes da primeira preparação)* Caso queira gravar o ambiente fora da pasta padrão (`%LOCALAPPDATA%`), clique em **Local dos dados…** e selecione uma pasta local gravável (pastas de rede são recusadas; após preparar, o local não muda).
3. Observe a mensagem em **Ambiente de processamento** e siga o botão indicado:

| Estado exibido na tela | Ação na interface |
|---|---|
| WSL disponível (com ou sem outras distros) | Clique em **Preparar / reparar Gene-In Desktop** (requer internet na 1ª vez) |
| WSL ausente | Clique em **Habilitar WSL no Windows**, autorize se solicitado, reinicie o Windows se pedido e abra **Gene-In Desktop** novamente |
| Erro de acesso, serviço ou virtualização | Clique em **Verificar novamente** após corrigir no Windows ou use **Salvar diagnóstico** |
| Ambiente já preparado | Clique em **Abrir Gene-In** |

4. Se o ambiente já estiver preparado e você quiser confirmar apenas que a interface principal carrega: clique em **Abrir Gene-In**, aguarde a tela inicial aparecer dentro da janela e encerre sem baixar bancos nem iniciar análises biológicas clicando em **Encerrar painel** na tela de preparação.
5. Para inspecionar o registro técnico da abertura sem processar dados, expanda **Diagnóstico da preparação** e use **Salvar diagnóstico**.

---

## 4. Solução dos problemas mais comuns

| Problema | Causa comum e o que fazer |
|---|---|
| **Aviso de "editor desconhecido" no Windows** | O instalador ainda não possui assinatura Authenticode. Só avance após confirmar que o SHA-256 de `Get-FileHash` coincide com `SHA256SUMS.txt`. |
| **Tela pede `Habilitar WSL no Windows`, mas o WSL já existe** | No PowerShell da mesma conta, execute `wsl --list --verbose`. Se responder sem erro (mesmo sem distros listadas), clique em **Verificar novamente**; se persistir, clique em **Salvar diagnóstico**. |
| **Erro de virtualização, permissão ou serviço (`HCS` / acesso negado)** | Verifique na BIOS/UEFI e nos recursos do Windows se a Virtualização e a Plataforma de Máquina Virtual estão ativas; use **Salvar diagnóstico** para preservar o erro original. |
| **Preparação recusada por espaço insuficiente** | Libere espaço no disco escolhido em **Local dos dados…** (ou no disco padrão do usuário) até superar `4 GB` (ideal `>= 12 GB`). |
| **`Local dos dados…` não aceita a pasta** | Pastas em rede (UNC/OneDrive não local) são recusadas; escolha um diretório local gravável. |
| **Painel demora para fechar após trabalho ativo** | A janela aguarda confirmação de encerramento seguro; escolha **Voltar** para esperar ou **Encerrar mesmo assim** (o ambiente interrompe tarefas órfãs após perder contato e preserva arquivos gravados). |

Para liberar instalações interrompidas no ambiente sem apagar projetos nem resultados, use **Liberar espaço** (com o painel encerrado). Para copiar dados/resultados para outra máquina, use **Exportar backup**.
