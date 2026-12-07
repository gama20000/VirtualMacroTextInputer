# Tarefas

*English version: [TASKS.md](../../TASKS.md) (versão de referência).*

## Fase atual: Fase 4 — Forgejo e publicação (em curso)

- [x] Repositório privado `VirtualMacroTextInputer` no Forgejo do utilizador
  (`Q-012`); histórico enviado pelo utilizador.
  - Validação: envio feito pelo utilizador. O agente não chega ao servidor
    (rede Tailscale), por isso não correu `git ls-remote`.
- [x] Documentação em inglês na raiz e em português em `docs/pt/` (`Q-028`),
  sem dados pessoais (endereço e utilizador do Forgejo, caminhos com o
  utilizador local).
  - Validação: ligações entre documentos verificadas por script; procura dos
    dados privados nos ficheiros.
- [x] Histórico reescrito (`Q-029`): autor e committer
  `gama20000 <87977333+gama20000@users.noreply.github.com>` em todos os
  commits; endereço e utilizador do Forgejo e caminhos com o utilizador local
  retirados dos ficheiros e das mensagens de todas as revisões.
  - Validação: `git log --format='%an %ae %cn %ce' | sort -u` e `git grep` em
    todas as revisões não encontraram nada pessoal.
- [x] Repositório `gama20000/VirtualMacroTextInputer` no GitHub, criado pelo
  utilizador (público desde 15-11-2026) e enviado; o `origin` tem os dois endereços
  de envio.
  - Validação: o `git push --force` do utilizador atualizou o Forgejo e o
    `git push` seguinte criou o `main` no GitHub (15-11-2026).
- [x] README: como clonar e enviar.
- [x] Repositório do GitHub tornado público pelo utilizador (15-11-2026).
- [x] Compilação num só ficheiro: `build.ps1 -OneFile` (`Q-034`).
- [ ] Workflow de release (`.github/workflows/release.yml`): primeira execução.
  - Critérios de aceitação: enviar a etiqueta `v0.5.0` publica uma release com
    `VirtualMacroTextInputer.exe` e o respetivo `.sha256`; o ficheiro
    descarregado corre no PC do utilizador.
  - Validação manual: o utilizador envia a etiqueta e abre o `.exe`
    descarregado.
  - Progresso: o workflow publicou as releases `v0.5.0`, `v0.6.0` e `v0.6.1`;
    o agente correu o ficheiro `v0.6.1` descarregado no PC do utilizador
    (06-12-2026); falta registar a verificação feita pelo utilizador.
- [x] Licença: MIT (`Q-030`), `LICENSE` na raiz.

## Fase 3 — Validação manual no Windows e distribuição

Retomada em 05-12-2026, a pedido do utilizador.

- [x] Percorrer a lista de verificação com o código-fonte (05-12-2026).
  - Validação: passos 1–103 de `docs/pt/VERIFICACAO-MANUAL.md`, com os
    resultados registados nesse documento; as falhas encontradas (36, 40, 86,
    93, 94, 99) e os achados de uma revisão independente foram corrigidos com
    testes de regressão (linhas 104–111). `pytest`: 218 passam.
  - Risco residual: passos parciais (2, 3, 17, 23, 30, 35, 84, 92, 108) e
    linhas 110 e 111, cobertas só por testes automáticos.
- [ ] Passos que o utilizador tem de fazer (👤): 26, 27, 32, 33, 85, 89.
- [ ] Repetir a verificação com o executável (`build.ps1` →
  `dist\VirtualMacroTextInputer\VirtualMacroTextInputer.exe`): os critérios de
  aceitação de [SPEC.md](SPEC.md#critérios-de-aceitação), e confirmar que os
  ícones e as traduções foram incluídos.
  - Progresso: verificação curta com o ficheiro da release `v0.6.1` em
    06-12-2026 (linhas indicadas em `docs/pt/VERIFICACAO-MANUAL.md`); falta
    repetir os restantes critérios de aceitação.

## Concluídas

### Por publicar (07-12-2026)

- [x] Separador «Macros»: os botões de criar (Nova macro, Contador, Espaço vazio)
  e o zoom passam para uma barra fixa por cima das grelhas, fora da zona que
  rola.
  - Validação: `pytest` 219 passam (teste novo: a barra não rola); capturas em
    Noturno/português e Diurno/inglês com 36 macros. Risco: a imagem do README
    `docs/images/settings.png` ainda mostra a disposição antiga.

### Versão 0.6.1 (05-12-2026)

- [x] Correções da verificação manual no Windows e de mais duas revisões (modo
  «colar», Sair, painel dentro do ecrã, barra de título, janela de
  configuração, campo Tecla, entrada de arranque com o Windows, ficheiros
  inválidos). Detalhes em `docs/pt/VERIFICACAO-MANUAL.md`.
  - Validação: `pytest` 218 passam; comportamento repetido no Windows a partir
    do código.

### Versão 0.5 (15-11-2026)

- [x] Contador: progresso ao longo da borda do botão do painel enquanto está
  premido (rato ou tecla); reposição ao atingir o tempo da pressão longa, uma
  vez, com sinal verde; som opcional por contador (`Q-032`).
- [x] Nova macro, contador ou espaço vazio inseridos logo a seguir à macro
  selecionada; sem seleção, no fim da área Ativo.
- [x] Linhas do painel, com páginas e setas ◀ ▶ quando os botões não cabem
  (`Q-031`); pré-visualização e painel real atualizados; gravado no
  `config.toml`.
- [x] Teclas multimédia (Reproduzir/Pausa, anterior, seguinte) num menu
  «Multimédia», com as verificações de conflito habituais; comportamento
  normal quando suspenso ou fora do âmbito (`Q-033`).
- [x] Ctrl+Z / Ctrl+Y anulam e refazem a eliminação de macros (mesma área,
  posição, definições e tecla); os campos de texto mantêm o seu Ctrl+Z.
  - Validação: `pytest` 186 passam, 1 ignorado; capturas do painel com
    páginas, progresso e sinal verificadas. Risco residual: passos 90–99 no
    Windows (sons do sistema, teclas multimédia no teclado do utilizador,
    tempos reais).

### Novo nome: Virtual Macro Text Inputer (13-11-2026)

- [x] Nome visível em janelas, ícone, executável, pasta de dados e arranque
  (`Q-026`); cópia da pasta antiga; limpeza da entrada de arranque antiga;
  aviso se a versão antiga estiver a correr. `pytest`: 171 passam, 1 ignorado.
  Risco residual: passos 87–89 no Windows.

### Revisões 2 a 6 do Codex (12-11-2026 a 13-11-2026)

- [x] Todos os achados confirmados e corrigidos, cada um com um teste de
  regressão; detalhe em `docs/pt/revisao-codex.md`. Risco residual: o modo
  «colar» só fica confirmado com o passo manual 86 no Windows.

### Fase 2 — Versão 0.4 (12-11-2026)

- [x] Núcleo, motor, interface, painel, arranque com o Windows de facto,
  traduções, README, lista de verificação (passos 62–85) e versão 0.4.0.
  `pytest`: 136 passam, 1 ignorado; capturas offscreen (Diurno e Noturno)
  revistas. Risco residual: o arrasto real com o rato, o hook com a captura por
  cima do botão e a barra de título sem moldura só se confirmam no Windows
  (Fase 3).

### Fase 1 — Revisão independente e correções (12-11-2026)

- [x] Revisão do Codex corrida pelo utilizador e guardada; P1 e P2 confirmados
  com testes que falhavam e corrigidos (`Q-017`). `pytest`: 110 passam, 1
  ignorado.
