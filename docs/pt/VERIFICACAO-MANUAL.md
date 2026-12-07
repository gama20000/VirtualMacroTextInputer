# Verificação manual no Windows

*English version: [MANUAL-CHECKLIST.md](../MANUAL-CHECKLIST.md). Os resultados registam-se aqui.*

Estes pontos não podem ser testados automaticamente: dependem do hook de teclado real, do foco das janelas e da área de notificação. Faça a verificação com `.\run-dev.ps1` (a consola mostra erros) e repita com `dist\VirtualMacroTextInputer\VirtualMacroTextInputer.exe`.

Legenda da coluna OK: ✅ verificado · ◐ parcial · ❌ falhou · ☐ por verificar ·
👤 tem de ser feito pelo utilizador. Verificação de 05-12-2026 feita pelo agente
no Windows 10 (um ecrã 1920×1080, teclado português), a partir do código, com
configurações de teste separadas: teclas e rato injetados com `SendInput`, hook
de teclado, área de transferência e janelas reais, e a entrada de arranque do
registo simulada, exceto onde foi reposta no fim. A verificação completa não
foi repetida com o executável compilado nem no Windows 11.

Em 06-12-2026 o agente fez uma verificação curta com o `.exe` descarregado da
release v0.6.1, com uma configuração de teste: linhas 1, 4, 5 (sem medir a
pausa), 11–13, 19, 20, 34–36, 52, 86 (modo escolhido no ficheiro; 22 colagens
certas), 105, 110 e 111. O teste impediu que as teclas enviadas pelo programa
chegassem aos hooks de outros programas.

Como começar:

1. Feche qualquer instância aberta (ícone junto ao relógio ▸ Sair), incluindo
   o «Macropad» antigo.
2. Faça duplo clique em `tools\macropad-teste.cmd`. Abre o programa com a
   configuração de teste, sem mexer nas suas macros reais.
3. Na configuração de teste, a macro «Exemplo» (tecla 4) tem o texto
   `a{Delay:5000}b` com 3 repetições, do passo 14. Para o passo 5, reponha
   `ABC{Tab}DEF{Delay:500}{Enter}` com 1 repetição.
4. Anote em cada linha ✅, ◐ ou ❌ (com uma nota curta do que viu).

Preparação: abra o Bloco de Notas e use o conjunto **Predefinido**, em que 1 → `3E03305`, 2 → `Z51.11{Enter}`, 3 → `C50.912` e 4 → `ABC{Tab}DEF{Delay:500}{Enter}`.

## Supressão de teclas

| # | Ação | Esperado | OK |
|---|---|---|---|
| 1 | Macros ativas, no Bloco de Notas prima `1` | aparece `3E03305`, sem o `1` | ✅ |
| 2 | Prima `Numpad1` (NumLock ligado) | aparece `1` (teclado numérico não é afetado) | ◐ com Numpad1 injetado; falta a tecla física |
| 3 | Mantenha `1` premido 2 s | `3E03305` uma única vez, sem `1111…` | ◐ auto-repetição simulada |
| 4 | Prima `2` | `Z51.11` e muda de linha | ✅ |
| 5 | Prima `4` | `ABC`, tabulação, `DEF`, pausa de ~0,5 s, nova linha | ✅ |
| 6 | Escreva `ç é ã` como título/texto de uma macro e dispare-a | acentos corretos | ✅ |

## Modificadores

| # | Ação | Esperado | OK |
|---|---|---|---|
| 7 | `Shift+1` | `!` (comportamento normal) | ✅ |
| 8 | `Ctrl+1`, `Alt+1` | comportamento normal da aplicação | ✅ |
| 9 | Preferências ▸ Modificadores ▸ "Disparar também…"; `Shift+1` | `3E03305` | ✅ |
| 10 | Volte a "Só a tecla isolada" | `Shift+1` volta a dar `!` | ✅ |

## Suspensão

| # | Ação | Esperado | OK |
|---|---|---|---|
| 11 | Tecla de suspensão (`Shift+Esc`; na 0.3 era `Ctrl+Alt+P`) | ícone cinzento com pausa; painel "Macros suspensas" | ✅ |
| 12 | Prima `1` | escreve `1` | ✅ |
| 13 | `Shift+Esc` | volta a ativo | ✅ |
| 14 | Crie uma macro `a{Delay:5000}b` com 3 repetições, dispare-a e prima `Shift+Esc` durante a pausa | só aparece `a`; nada mais é escrito | ✅ |
| 15 | Saia e volte a abrir o programa com as macros suspensas | arranca suspenso e com o mesmo conjunto | ✅ |

## Âmbito

| # | Ação | Esperado | OK |
|---|---|---|---|
| 16 | Âmbito ▸ Apenas `notepad.exe`; prima `1` no Bloco de Notas | `3E03305` | ✅ |
| 17 | Prima `1` no Explorador/browser | `1` normal; o painel indica "fora do âmbito" | ◐ verificado com uma janela de teste de outro processo, não no Explorador/browser |
| 18 | Dispare `a{Delay:3000}b` e mude de janela com Alt+Tab durante a pausa | `b` não é escrito em lado nenhum | ✅ |

## Painel e foco

| # | Ação | Esperado | OK |
|---|---|---|---|
| 19 | Ícone ▸ Mostrar painel. Clique no Bloco de Notas, coloque o cursor a meio do texto e clique num botão do painel | o texto entra no cursor; o Bloco de Notas continua ativo (barra de título ativa) | ✅ |
| 20 | Continue a escrever no teclado logo a seguir | as teclas continuam a ir para o Bloco de Notas | ✅ |
| 21 | Preferências: opacidade 40 % e desligar "sempre por cima" | o painel fica translúcido e pode ficar atrás de outras janelas | ✅ |
| 22 | Feche o painel no ✕ | o painel desaparece e as teclas continuam a funcionar | ✅ |

## Ícone e segundo plano

| # | Ação | Esperado | OK |
|---|---|---|---|
| 23 | Menu do ícone: Abrir configuração, Mostrar/ocultar painel, Conjunto ativo, Suspender/Reativar, Sair | todas as opções funcionam | ◐ ações do menu acionadas por código; falta o botão direito real |
| 24 | Feche a janela de configuração | o programa continua (ícone presente, teclas ativas) | ✅ |
| 25 | Execute o programa uma segunda vez | não abre uma segunda instância; mostra a configuração existente | ✅ |
| 26 | Reinicie a sessão do Windows | arranca automaticamente; sem atalho no ambiente de trabalho | 👤 reinício da sessão |
| 27 | Desative "Arrancar com o Windows" e reinicie a sessão | não arranca | 👤 reinício da sessão |

## Ficheiros TOML

| # | Ação | Esperado | OK |
|---|---|---|---|
| 28 | Edite `conjuntos\predefinido.toml` (texto da tecla 1 → `TESTE`) e guarde | prima `1` → `TESTE`, sem reiniciar | ✅ |
| 29 | Escreva `texto = "a{Entr}"` e guarde | aviso com ficheiro/linha/coluna; `1` continua a escrever `TESTE` | ✅ |
| 30 | Com o editor do VS Code (grava por substituição), corrija e guarde | recarrega | ◐ substituição atómica verificada; não com o VS Code |
| 31 | Com as macros suspensas, guarde uma alteração válida | continuam suspensas | ✅ |

## Administrador (limitação esperada)

| # | Ação | Esperado | OK |
|---|---|---|---|
| 32 | Abra o Bloco de Notas "como administrador" e prima `1` | escreve `1` (o Windows impede a interceção) | 👤 UAC |
| 33 | Execute o programa como administrador e repita | `3E03305` | 👤 UAC |

## Versão 0.2 — interface

| # | Ação | Esperado | OK |
|---|---|---|---|
| 34 | Ícone junto ao relógio com macros ativas / suspensas | contorno ciano / cinzento com ponto vermelho | ✅ |
| 35 | Ícone das janelas, da barra de tarefas e do `.exe` | logótipo (tecla «1» → cursor) | ✅ |
| 36 | Preferências ▸ Tema ▸ Diurno | interface clara; barra de título preta com texto e botões legíveis (configuração, painel e caixas de diálogo) | ✅ falhava (barra de título branca), corrigido e repetido |
| 37 | Tema ▸ Noturno | interface e barra de título escuras | ✅ |
| 38 | Tema ▸ Automático; mude o modo das aplicações no Windows (claro/escuro) | o programa acompanha em poucos segundos | ✅ |
| 39 | Separadores | Macros · Painel · Âmbito · Preferências | ✅ |
| 40 | Botões **Ativo**/**Suspenso**: clique e use Tab + Espaço | mudam o estado; foco visível; cores distintas | ✅ o Tab não chegava a «Suspenso», corrigido e repetido |
| 41 | Preferências do painel: mude colunas, tamanho, cores, estilos | a pré-visualização muda logo; o painel real (se aberto) também | ✅ |
| 42 | **Repor predefinição** | volta ao aspeto original | ✅ |
| 43 | **Nova macro** (um clique) | aparece exatamente uma macro, sem tecla, cursor no texto | ✅ |
| 44 | Dê a duas macros o mesmo texto | ambas com contorno/selo amarelo «=» e explicação no editor | ✅ |
| 45 | Dê a duas macros a mesma tecla | selo vermelho «!» e mensagem «conflito de tecla» | ✅ |
| 46 | Selecione uma macro (clique na grelha) e prima Delete | pede confirmação; «Não voltar a perguntar» desativa as próximas | ✅ |
| 47 | No campo Texto, prima Delete/Ctrl+C/Ctrl+V | edição normal de texto; nenhuma macro é eliminada/copiada | ✅ |
| 48 | Com a grelha em foco: Ctrl+C e Ctrl+V | aparece uma cópia (sem tecla se a tecla estiver ocupada) | ✅ |
| 49 | Arquivar uma macro e premir a sua tecla | a tecla funciona normalmente; a macro não aparece no painel | ✅ |
| 50 | Pesquisar no arquivo por título, texto e tecla | filtra as macros arquivadas | ✅ |
| 51 | Restaurar uma macro cuja tecla está ocupada: Cancelar / Substituir | Cancelar não muda nada; Substituir troca as duas (a ativa vai para o arquivo) | ✅ |
| 52 | Preferências ▸ Idioma ▸ English | toda a interface, menu do ícone e diálogos em inglês; títulos das macros inalterados | ✅ |
| 53 | Feche e reabra o programa | tema, idioma e estilo do painel mantêm-se | ✅ |

## Versão 0.3 — painel e seleção

| # | Ação | Esperado | OK |
|---|---|---|---|
| 54 | Arraste uma macro ativa para baixo da linha «Arquivo» e largue | contorno tracejado ao passar; arquivada logo; teclas das outras não mudam | ✅ |
| 55 | Ctrl+clique em 3 macros, depois Shift+clique noutra | seleção individual / intervalo; editor indica «n macros selecionadas» | ✅ |
| 56 | Com várias selecionadas: arrastar para «Arquivo» | todas arquivadas | ✅ |
| 57 | Com várias selecionadas: Delete | confirmação com a quantidade; Cancelar não apaga | ✅ |
| 58 | Separador «Painel» com a janela maximizada | pré-visualização centrada e igual ao painel real | ✅ |
| 59 | Botões Ativo/Suspenso no painel (com o cursor no Bloco de Notas) | mudam o estado; o Bloco de Notas mantém o foco; configuração e ícone acompanham | ✅ |
| 60 | Roda do rato sobre o painel | para cima mais opaco, para baixo mais transparente; mostra «Opacidade n %»; outras janelas inalteradas | ✅ |
| 61 | Caixas de verificação e setas dos campos numéricos (pasta com acentos/espaços) | visíveis e com o estado correto | ✅ |

## Versão 0.4 — organização, atalhos e preferências

Antes de começar: na configuração de teste, a tecla de suspensão anterior
(`Ctrl+Alt+P`) deve ter passado para `Shift+Escape`, com um aviso no ícone.

| # | Ação | Esperado | OK |
|---|---|---|---|
| 62 | Primeiro arranque da 0.4 com uma configuração que tinha `Ctrl+Alt+P` | aviso de migração; Preferências mostra `Shift+Escape`; não volta a avisar no arranque seguinte | ✅ |
| 63 | Shift+Esc no Bloco de Notas | suspende/reativa; Esc sozinho continua normal | ✅ |
| 64 | Shift+F12 no Bloco de Notas (também com as macros suspensas) | mostra/oculta o painel; o Bloco de Notas mantém o foco | ✅ |
| 65 | Painel: barra de título | cores do tema (preta no Diurno, escura no Noturno); mostra o conjunto e «Shift+F12 mostra/oculta»; ✕ oculta o painel | ✅ |
| 66 | Arraste a barra de título do painel, feche e reabra o programa | o painel move-se sem tirar o foco; reabre na mesma posição | ✅ |
| 67 | Separador Macros: área «Ativo» | centrada, com o mesmo tamanho, cores, colunas e espaçamento do painel; o título «Ativo (n)» tem o estilo de «Arquivo (n)» | ✅ |
| 68 | **Espaço vazio**, depois arraste-o para o meio dos botões | tracejado na configuração; no painel a célula fica vazia e não reage a cliques | ✅ |
| 69 | Arraste um botão para cima de um espaço vazio | trocam de lugar; gravado logo | ✅ |
| 70 | Arraste um botão para entre dois outros (Ativo) e para entre dois arquivados | linha azul na posição; fica exatamente aí; teclas inalteradas | ✅ |
| 71 | Arraste um arquivado para «Ativo», entre dois botões | restaurado nessa posição; com conflito de tecla pede confirmação (Cancelar não muda nada) | ✅ |
| 72 | Arraste um espaço vazio para «Arquivo» | não é arquivado; mensagem na barra de estado | ✅ |
| 73 | Selecione uma macro arquivada, Ctrl+C, Ctrl+V | a cópia aparece no Arquivo, logo a seguir à original | ✅ |
| 74 | Rato sobre um botão (janela ativa), prima F8 | etiqueta amarela «Tecla…» enquanto o rato está por cima; F8 fica atribuída e gravada | ✅ |
| 75 | Rato sobre um botão, prima a tecla de outra macro ativa | aviso «já está atribuída»; marque «Não voltar a mostrar»; a seguir só aparece na barra de estado; Preferências mostra a opção desmarcada | ✅ |
| 76 | Rato sobre um botão, prima Shift+Esc e Shift+F12 | não suspende nem mostra o painel; aviso de tecla global | ✅ |
| 77 | Rato sobre um botão, mude para o Bloco de Notas com Alt+Tab e prima 1 | a macro 1 funciona no Bloco de Notas (a captura só vale com a configuração ativa) | ✅ |
| 78 | Rato sobre um botão: Delete, Ctrl+C, Ctrl+V, Tab, Esc | mantêm as funções (Esc cancela sem atribuir) | ✅ |
| 79 | **Contador**: no painel, 3 cliques curtos; depois manter premido 1 s | 1, 2, 3; ao manter premido volta a 0 sem somar | ✅ |
| 80 | Contador com incremento 5, reposição 10, pressão longa 500 ms; atribua F9; no Bloco de Notas toque F9 e mantenha F9 | soma 5; manter repõe 10; nada é escrito no Bloco de Notas | ✅ |
| 80a | Com a configuração à frente (foco fora dos campos de texto, rato fora dos botões), toque e mantenha F9 | conta e repõe, tal como no Bloco de Notas; num campo de texto F9 não conta | ✅ |
| 80b | Contador num conjunto com âmbito só `notepad.exe`; com o Explorador à frente, clique no contador do painel e prima F9 | botão desativado e F9 normal; com o Bloco de Notas à frente volta a contar | ✅ |
| 80c | Prima e mantenha F9, suspenda com o rato (botão Suspenso do painel) e largue F9 | a contagem não muda | ✅ |
| 81 | Feche e reabra o programa | a contagem e a configuração do contador mantêm-se | ✅ |
| 82 | Separador Painel: posição do título/tecla em todas as combinações | pré-visualização e painel real iguais; título e tecla nunca se sobrepõem | ✅ |
| 83 | Preferências: marque «Não pedir confirmação…» e elimine uma macro | elimina sem perguntar; desmarcar volta a perguntar (sem reiniciar) | ✅ |
| 84 | Preferências: desmarque e marque «Arrancar automaticamente com o Windows»; veja Gestor de Tarefas ▸ Aplicações de arranque | aplicado logo; o programa aparece «Ativado»; desativado no Gestor de Tarefas e voltado a marcar → volta a «Ativado» | ◐ registo verificado, com a desativação do Gestor de Tarefas simulada; falta ver no Gestor de Tarefas |
| 85 | Reinicie sessão do Windows com o arranque ativo | o programa arranca sozinho com a mesma pasta de configuração | 👤 reinício da sessão |
| 86 | Preferências ▸ Modo de texto «Colar»; copie «antigo» para a área de transferência; no Bloco de Notas prima a tecla de uma macro com `Olá{Enter}mundo` | escreve «Olá», muda de linha e escreve «mundo» (com acentos); a área de transferência fica com o texto da macro; nenhum erro | ✅ às vezes não colava, corrigido e repetido |

## Novo nome — Virtual Macro Text Inputer

| # | Ação | Esperado | OK |
|---|---|---|---|
| 87 | Com o Macropad antigo a correr, abra o programa novo (`run-dev.ps1`) | aviso para fechar o Macropad antigo; o novo não arranca | ✅ |
| 88 | Feche o antigo e abra o novo | janelas, ícone e menus com «Virtual Macro Text Inputer»; as suas macros e preferências estão lá (copiadas de `%APPDATA%\Macropad`, que continua a existir) | ✅ |
| 89 | Com «Arrancar com o Windows» ativo, veja Gestor de Tarefas ▸ Aplicações de arranque | aparece só a entrada nova, ativada; a «Macropad» desapareceu | 👤 ver no Gestor de Tarefas |

## Versão 0.5

| # | Ação | Esperado | OK |
|---|---|---|---|
| 90 | Contador no painel com pressão longa de 1500 ms: mantenha-o premido com o rato | uma linha verde percorre a borda a partir de cima; aos 1,5 s a contagem é reposta logo, com sinal verde, ainda premido; continuar premido não repete; ao largar não soma | ✅ |
| 91 | O mesmo contador com F9 no Bloco de Notas: mantenha F9 premida com o painel visível | o mesmo progresso e reposição no botão do painel com F9 ainda premida; nada é escrito | ✅ |
| 92 | Editor do contador: «Som ao repor» ▸ «Aviso», clique em «Testar» e depois reponha mantendo premido | toca o som de aviso do Windows no «Testar» e na reposição; com «Nenhum» não há som | ◐ chamada do som confirmada, não ouvida |
| 93 | Selecione a 2.ª macro e clique em «Nova macro»; depois «Contador»; clique numa zona vazia da grelha (sem seleção) e «Espaço vazio» | a macro fica logo a seguir à 2.ª, o contador logo a seguir à nova macro; o espaço vai para o fim do Ativo; o novo item fica selecionado | ✅ o clique numa zona vazia deixava uma seleção invisível, corrigido e repetido |
| 94 | Separador Painel: 3 colunas e 2 linhas, com 8 botões | pré-visualização e painel real mostram 6 células e ◀ 1 / 2 ▶; ▶ mostra o resto num painel do mesmo tamanho; clicar nas setas não tira o foco ao Bloco de Notas; a definição mantém-se depois de reiniciar | ✅ o painel crescia para fora do ecrã, corrigido e repetido |
| 95 | Linhas «Todas», depois 5 linhas com 8 botões e 3 colunas | sem setas; o painel só ocupa as linhas necessárias | ✅ |
| 96 | Editor ▸ «Multimédia» ▸ «Faixa seguinte» numa macro; no Bloco de Notas prima a tecla ⏭ do teclado | a macro executa; o leitor de música não muda de faixa | ✅ |
| 97 | Suspenda (Shift+Esc) e prima ⏭; depois, ativo mas com uma janela fora do âmbito, prima ⏭ | o leitor de música muda de faixa nos dois casos | ✅ |
| 98 | Atribua «Faixa seguinte» a uma segunda macro | aviso «já atribuída»; nada muda | ✅ |
| 99 | Elimine duas macros (uma ativa, uma arquivada), Ctrl+Z, Ctrl+Y, Ctrl+Z; depois escreva no campo Título e prima Ctrl+Z | voltam aos mesmos sítios com as mesmas teclas; Ctrl+Y elimina-as de novo; no campo, Ctrl+Z só desfaz o texto | ✅ o Ctrl+Z deixava de funcionar depois de eliminar a última arquivada, corrigido e repetido |

## Zoom da pré-visualização e troca de posição

| # | Ação | Esperado | OK |
|---|---|---|---|
| 100 | *Macros*: −, +, clicar na percentagem; Ctrl+roda do rato sobre a grelha | as pré-visualizações Ativo e Arquivo reduzem e aumentam (30–200 %); a percentagem volta a 100 %; o painel real mantém o tamanho | ✅ |
| 101 | Com muitas macros, subir o divisor por cima do editor, clicar em **Ajustar** e redimensionar a janela | a grelha Ativo completa cabe na área visível e continua a caber ao redimensionar; −/+ desligam o Ajustar | ✅ |
| 102 | A 50 % e a 150 %: arrastar uma macro para o centro de outra, junto à margem e para um espaço vazio | centro: contorno tracejado e trocam; margem: linha azul e insere; espaço vazio: trocam | ✅ |
| 103 | Arrastar uma macro ativa para o centro de uma arquivada com a tecla de outra ativa | confirmação como em «Restaurar»; Cancelar não muda nada; Substituir troca-as e manda a que estava em conflito para o Arquivo | ✅ |

## Correções da revisão de 05-12-2026

| # | Ação | Esperado | OK |
|---|---|---|---|
| 104 | Definições ▸ Macros: percorra o editor com Tab, passando pelo campo **Tecla**; depois clique nele (ou Enter) e prima Esc | o Tab só avança e não grava nada; clique ou Enter começa a gravar; Esc cancela | ✅ |
| 105 | Com a configuração e o painel abertos, ícone ▸ Sair; volte a abrir | o processo termina; o painel volta visível | ✅ no `.exe`, com o menu do ícone |
| 106 | Ponha o painel junto ao canto inferior direito e acrescente botões | o painel fica dentro do ecrã | ✅ |
| 107 | Clique numa zona vazia da grelha e prima Delete | nada é eliminado | ✅ |
| 108 | Desative o programa no Gestor de Tarefas ▸ Aplicações de arranque e volte a abri-lo | continua desativado | ◐ desativação simulada no registo |
| 109 | Abra uma instância com `--config-dir` havendo outra entrada de arranque; depois, com ela aberta, abra o programa com outra pasta | a entrada de arranque não muda; a segunda abertura avisa e não faz mais nada | ✅ |
| 110 | Ponha um erro no `config.toml`, abra o programa e mude uma preferência | uma cópia `config.toml.invalido-…` guarda o texto anterior; a entrada de arranque não muda | ✅ no `.exe`, com uma entrada de arranque de teste, reposta no fim |
| 111 | Com o histórico da área de transferência ligado (Win+V), dispare uma macro no modo *Colar* e abra o histórico | o texto da macro não aparece | ✅ no `.exe`; histórico lido pela API do Windows, com um texto de controlo |
