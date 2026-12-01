# Portas do dashboard

O Gene-In Desktop abre o painel pela opção `--ready-file`: o servidor escreve num recibo exclusivo a URL da porta efetivamente selecionada, e o aplicativo aguarda esse recibo e confere a identidade do servidor antes de abrir a janela. Assim, uma porta padrão ocupada não faz o aplicativo abrir outro serviço. Recibos existentes são rejeitados, sem sobrescrita.

Execute `make ux` ou `make ux PORT=8765`. A porta solicitada é a primeira opção; se estiver ocupada ou se o sistema negar permissão de uso, o inicializador tenta as próximas 19 portas, sem ultrapassar 65535. Abra o endereço impresso em `Painel ativo em:`: ele contém a porta efetivamente usada.

No WSL, o inicializador consulta também os listeners TCP do Windows via PowerShell, pois uma porta disponível no Linux pode apontar para outro aplicativo no navegador do Windows. Se essa consulta não estiver disponível, um aviso informa que somente o WSL será verificado. A consulta é uma fotografia do momento da inicialização; não diagnostica bloqueios de firewall ou mudanças posteriores na rede.

Para exigir uma porta específica sem alternativas:

```bash
python3 scripts/ux_dashboard.py --host 127.0.0.1 --port 8000 --strict-port
```

A lógica fica em `scripts/dashboard/server.py`: `_windows_listener_ports` consulta o Windows e `_bind_server` faz as tentativas limitadas de abertura. Erros alheios à disponibilidade/permissão da porta continuam sendo propagados. Os testes ficam em `scripts/tests/test_dashboard_server.py`.

## Chave de sessão

Este documento vale para o painel aberto por `make ux` ou `scripts/ux_dashboard.py`. Cada início gera uma chave nova, impressa na URL (`http://127.0.0.1:PORTA/?t=CHAVE`); na primeira abertura ela vira um cookie `HttpOnly; SameSite=Strict`. Sem esse cookie, ou com `Host`, `Origin` ou `Sec-Fetch-Site` de outro site, o painel responde 403. Dentro do Gene-In Desktop, o aplicativo usa a própria sessão e não precisa desse endereço.

O servidor permanece restrito a loopback. Nenhum processo que ocupa outra porta é encerrado.
