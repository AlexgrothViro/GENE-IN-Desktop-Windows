# Security policy

## Reporting a vulnerability

Please do **not** open a public issue for a security problem. Use GitHub's private reporting instead: on the repository page, open **Security → Report a vulnerability**. You will get an answer there; please allow up to 14 days.

Useful details: the Gene-In Desktop version, the Windows version, how to reproduce the problem, what an attacker could do with it and, if possible, the file from **Salvar diagnóstico** (*Save diagnostics*). Remove anything private from that file before sending it.

## Scope

Gene-In Desktop runs locally. Its analysis panel listens only on `127.0.0.1` and requires a session key. Reports about the installer, the application, the analysis panel, the WSL environment it manages and the handling of input files (FASTQ, FASTA, manifests) are in scope. Scientific limitations, such as sensitivity on real samples, are not security issues; please open a normal issue for them.

## Supported versions

Only the latest release receives security fixes.

---

# Política de segurança

Não abra uma issue pública para um problema de segurança. Use o relato privado do GitHub: na página do repositório, **Security → Report a vulnerability**. Informe a versão do Gene-In Desktop e do Windows, como reproduzir, o que um atacante conseguiria fazer e, se possível, o arquivo de **Salvar diagnóstico**, sem dados privados. Só a versão mais recente recebe correções de segurança.
