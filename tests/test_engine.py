import threading
import time

from conftest import OTHER, TARGET, make_config, wait_idle

from macropad.core.engine import CANCEL_SUSPEND, CANCEL_WINDOW, Engine, KeyEvent, WindowInfo
from macropad.core.model import Macro, Scope, Settings

CTRL = frozenset({"Ctrl"})
HK = frozenset({"Shift"})          # tecla de suspensão: Shift+Escape
HKEY = "Escape"


def down(k, mods=frozenset(), ours=False):
    return KeyEvent(k, True, mods, ours)


def up(k, mods=frozenset()):
    return KeyEvent(k, False, mods)


# ---------------------------------------------------------------- supressão
def test_tecla_ativa_suprime_e_envia(engine, fake):
    assert engine.handle_key(down("1")) is True
    assert engine.handle_key(up("1")) is True
    wait_idle(engine)
    assert fake.typed() == "3E03305"


def test_suspenso_nao_suprime(engine, fake):
    engine.set_suspended(True)
    assert engine.handle_key(down("1")) is False
    assert engine.handle_key(up("1")) is False
    assert fake.log == []


def test_tecla_sem_macro_passa(engine, fake):
    assert engine.handle_key(down("5")) is False
    assert engine.handle_key(down("Numpad1")) is False


def test_modificadores_exatos_mantem_comportamento_normal(engine, fake):
    for mods in (CTRL, frozenset({"Alt"}), frozenset({"Shift"})):
        assert engine.handle_key(down("1", mods)) is False
        assert engine.handle_key(up("1", mods)) is False
    assert fake.log == []


def test_modo_ignorar_modificadores(fake):
    e = Engine(fake)
    s = Settings(modificadores="ignorar")
    e.set_config(make_config([Macro("A", "1", "x"), Macro("B", "Ctrl+1", "y")], settings=s))
    assert e.handle_key(down("1", frozenset({"Shift"}))) is True   # cai na tecla simples
    e.handle_key(up("1")); wait_idle(e)
    assert e.handle_key(down("1", CTRL)) is True                    # correspondência exata
    e.handle_key(up("1")); wait_idle(e)
    assert fake.typed() == "xy"


def test_combinacao_configurada(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "Ctrl+1", "x")]))
    assert e.handle_key(down("1")) is False
    e.handle_key(up("1"))
    assert e.handle_key(down("1", CTRL)) is True


def test_autorepeticao_nao_redispara(engine, fake):
    assert engine.handle_key(down("1"))
    wait_idle(engine)
    for _ in range(5):                      # auto-repetição do Windows
        assert engine.handle_key(down("1")) is True
    wait_idle(engine)
    assert fake.typed() == "3E03305"
    engine.handle_key(up("1"))
    engine.handle_key(down("1")); engine.handle_key(up("1"))
    wait_idle(engine)
    assert fake.typed() == "3E03305" * 2


def test_autorepeticao_de_tecla_que_passou_continua_a_passar(engine, fake):
    # 1 premido com Ctrl (passa); Ctrl libertado enquanto 1 continua premido.
    assert engine.handle_key(down("1", CTRL)) is False
    assert engine.handle_key(down("1")) is False
    assert engine.handle_key(up("1")) is False
    assert fake.log == []


def test_eventos_proprios_ignorados(engine, fake):
    assert engine.handle_key(down("1", ours=True)) is False
    assert fake.log == []


def test_proprio_processo_em_primeiro_plano_nao_dispara(engine, fake):
    fake.fg = WindowInfo(9, fake.own_pid(), "C:\\macropad.exe")
    assert engine.handle_key(down("1")) is False


# --------------------------------------------------------------- âmbito
def test_ambito_por_aplicacao(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "x")],
                             scope=Scope("aplicacoes", ["EDITOR.EXE"])))
    assert e.handle_key(down("1")) is True        # Editor.exe em primeiro plano
    e.handle_key(up("1")); wait_idle(e)
    fake.fg = OTHER
    assert e.handle_key(down("1")) is False       # fora do âmbito: comportamento normal
    assert e.handle_key(up("1")) is False
    ok, why = e.trigger(0)
    assert not ok and "fora do âmbito" in why     # o painel respeita o âmbito


def test_ambito_com_caminho_completo(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "x")],
                             scope=Scope("aplicacoes", ["c:/program files/app/editor.exe"])))
    assert e.handle_key(down("1")) is True


# ---------------------------------------------------- repetições / execução
def test_repeticoes_e_intervalo(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "ab{Enter}", repeticoes=3, intervalo_ms=30)]))
    t0 = time.monotonic()
    e.handle_key(down("1")); e.handle_key(up("1"))
    wait_idle(e)
    assert fake.typed() == "ab{Enter}" * 3
    assert time.monotonic() - t0 >= 0.055


def test_disparos_durante_execucao_sao_ignorados(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Delay:150}b"), Macro("B", "2", "zz")]))
    e.handle_key(down("1")); e.handle_key(up("1"))
    time.sleep(0.03)
    assert e.handle_key(down("2")) is True        # suprimida, mas ignorada
    e.handle_key(up("2"))
    assert e.trigger(1)[0] is False
    wait_idle(e)
    assert fake.typed() == "ab"


def test_suspensao_interrompe_durante_delay(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Delay:5000}b", repeticoes=3)]))
    e.handle_key(down("1")); e.handle_key(up("1"))
    time.sleep(0.05)
    run = e.running
    t0 = time.monotonic()
    assert e.handle_key(down(HKEY, HK)) is True    # hotkey Shift+Escape durante o Delay
    e.handle_key(up(HKEY, HK))
    wait_idle(e, 1.0)
    assert time.monotonic() - t0 < 0.5
    assert run.cancel_reason == CANCEL_SUSPEND
    assert fake.typed() == "a"
    assert e.suspended
    # com macros suspensas a tecla volta ao normal
    assert e.handle_key(down("1")) is False


def test_suspensao_interrompe_intervalo_entre_repeticoes(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a", repeticoes=5, intervalo_ms=3000)]))
    e.handle_key(down("1"))
    time.sleep(0.05)
    e.set_suspended(True)
    wait_idle(e, 1.0)
    assert fake.typed() == "a"


def test_hotkey_reativa_e_nao_reativa_por_si(engine):
    engine.handle_key(down(HKEY, HK)); engine.handle_key(up(HKEY, HK))
    assert engine.suspended
    engine.handle_key(down(HKEY, HK)); engine.handle_key(up(HKEY, HK))
    assert not engine.suspended


def test_mudanca_de_janela_interrompe(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Delay:3000}b")]))
    e.handle_key(down("1"))
    time.sleep(0.05)
    fake.fg = OTHER
    wait_idle(e, 1.0)
    assert e is not None and fake.typed() == "a"


def test_mudanca_de_janela_entre_passos(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Enter}b{Tab}c")]))

    def switch(ev):
        if ev == ("key", "Enter"):
            fake.fg = OTHER
    fake.on_send = switch
    finished = []
    e.add_listener(lambda ev, p: finished.append(p) if ev == "finished" else None)
    e.handle_key(down("1"))
    wait_idle(e)
    assert fake.typed() == "a{Enter}"
    assert finished[-1]["cancelled"] == CANCEL_WINDOW


def test_recarregamento_nao_altera_execucao_em_curso(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Delay:100}b")]))
    e.handle_key(down("1"))
    time.sleep(0.03)
    e.set_config(make_config([Macro("A", "1", "XYZ")]))
    wait_idle(e)
    assert fake.typed() == "ab"
    e.handle_key(up("1"))
    e.handle_key(down("1")); wait_idle(e)
    assert fake.typed() == "abXYZ"


def test_recarregamento_nao_ativa_macros(engine):
    engine.set_suspended(True)
    engine.set_config(make_config([Macro("A", "1", "x")]))
    assert engine.suspended


def test_espera_libertacao_de_modificadores(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "Ctrl+1", "x{Enter}")]))
    fake.mods = CTRL
    e.handle_key(down("1", CTRL))
    time.sleep(0.1)
    assert fake.log == []           # aguarda que o utilizador largue o Ctrl
    fake.mods = frozenset()
    wait_idle(e)
    assert fake.typed() == "x{Enter}"


def test_painel_dispara_na_janela_em_primeiro_plano(engine, fake):
    ok, _ = engine.trigger(1)
    assert ok
    wait_idle(engine)
    assert fake.typed() == "X{Enter}"
    engine.set_suspended(True)
    assert engine.trigger(0) == (False, "macros suspensas")


def test_hotkey_durante_captura_nao_e_intercetada(engine):
    engine.capture_mode = True
    assert engine.handle_key(down(HKEY, HK)) is False
    assert not engine.suspended


def test_macros_arquivadas_fora_das_teclas_e_do_painel(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a", arquivada=True), Macro("B", "2", "b")]))
    assert e.handle_key(down("1")) is False           # tecla normal
    e.handle_key(up("1"))
    ok, why = e.trigger(0)
    assert not ok and "arquivada" in why
    assert fake.log == []


def test_macro_sem_texto_nao_suprime_tecla(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("Nova", "1", "")]))
    assert e.handle_key(down("1")) is False
    assert e.trigger(0)[0] is False


def test_trigger_com_indice_fora_do_intervalo_nao_executa(engine, fake):
    # Revisão Codex P2: índices negativos não podem apontar para o fim da lista.
    for idx in (-1, -2, 2, 99):
        ok, _ = engine.trigger(idx)
        assert ok is False
    time.sleep(0.05)
    assert fake.log == []


# ------------------------------------------------------------ versão 0.4
def _events(e):
    got = []
    e.add_listener(lambda ev, p: got.append((ev, p)))
    return got


def test_tecla_do_painel_alterna_mesmo_suspenso(engine):
    got = _events(engine)
    F12 = frozenset({"Shift"})
    assert engine.handle_key(down("F12", F12)) is True
    assert engine.handle_key(up("F12", F12)) is True
    engine.set_suspended(True)
    assert engine.handle_key(down("F12", F12)) is True
    assert [ev for ev, _ in got].count("toggle_panel") == 2


def test_contador_por_tecla_toque_soma_e_manter_repoe(fake):
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1", incremento=2,
                                    reposicao=10, pressao_longa_ms=200)]))
    got = _events(e)
    assert e.handle_key(down("5")) is True
    assert e.handle_key(down("5")) is True          # auto-repetição: suprimida, sem efeito
    assert e.handle_key(up("5")) is True
    time_ = __import__("time")
    e.handle_key(down("5")); time_.sleep(0.3)
    # repõe ao fim do tempo, ainda com a tecla premida
    assert [p["action"] for ev, p in got if ev == "counter"] == ["inc", "reset"]
    time_.sleep(0.3)                                 # continuar premida não repete
    e.handle_key(up("5"))
    counters = [p for ev, p in got if ev == "counter"]
    assert [c["action"] for c in counters] == ["inc", "reset"]
    assert counters[0]["step"] == 2 and counters[1]["value"] == 10
    assert fake.log == []                            # não escreve nada


def test_contador_respeita_suspensao_e_ambito(fake):
    from macropad.core.model import Macro, Scope
    e = Engine(fake)
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1")],
                             scope=Scope("aplicacoes", ["outro.exe"])))
    assert e.handle_key(down("5")) is False          # fora do âmbito: tecla normal
    e.handle_key(up("5"))
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1")]))
    e.set_suspended(True)
    assert e.handle_key(down("5")) is False
    assert e.counter_press(0, False)[0] is False
    e.set_suspended(False)
    e.handle_key(up("5"))
    assert e.counter_press(0, True)[0] is True


def test_espacos_e_contadores_nao_executam(fake):
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro(tipo="espaco"), Macro("C", tipo="contador", id="c")]))
    assert e.trigger(0)[0] is False and e.trigger(1)[0] is False


def test_contador_revalida_ao_largar_a_tecla(fake):
    """Revisão Codex: suspender (ou sair do âmbito) entre premir e largar a
    tecla de um contador não altera a contagem."""
    from macropad.core.model import Macro, Scope
    e = Engine(fake)
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1")],
                             scope=Scope("aplicacoes", ["editor.exe"])))
    got = _events(e)
    assert e.handle_key(down("5")) is True
    e.set_suspended(True)
    assert e.handle_key(up("5")) is True             # keyup suprimido, mas sem contar
    e.set_suspended(False)
    assert e.handle_key(down("5")) is True
    fake.fg = OTHER                                  # mudou para fora do âmbito
    assert e.handle_key(up("5")) is True
    assert [ev for ev, _ in got if ev == "counter"] == []
    # o contador mudou de posição entre premir e largar: conta o mesmo id
    fake.fg = TARGET
    e.handle_key(down("5"))
    e.set_config(make_config([Macro("X", "9"), Macro("C", "5", tipo="contador", id="c1")],
                             scope=Scope("aplicacoes", ["editor.exe"])))
    e.handle_key(up("5"))
    c = [p for ev, p in got if ev == "counter"]
    assert len(c) == 1 and c[0]["id"] == "c1" and c[0]["index"] == 1


def test_contador_no_painel_respeita_o_ambito(fake):
    from macropad.core.model import Macro, Scope
    e = Engine(fake)
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1")],
                             scope=Scope("aplicacoes", ["editor.exe"])))
    assert e.counter_press(0, False)[0] is True
    fake.fg = OTHER
    assert e.counter_allowed()[0] is False
    assert e.counter_press(0, False)[0] is False
    # janela do próprio Macropad à frente: o contador funciona (não escreve)
    fake.fg = WindowInfo(9, fake.own_pid(), "C:\\macropad.exe")
    assert e.counter_press(0, False)[0] is True
    assert e.handle_key(down("5")) is False          # o hook deixa a tecla para a janela
    assert e.counter_for(__import__("macropad.core.keys", fromlist=["Binding"])
                         .Binding("5")) == 0


# ------------------------------------------------- terceira revisão do Codex
def _two_sets(*, counter=False):
    from macropad.core.model import Config, Macro, MacroSet, Scope, Settings
    if counter:
        a = [Macro("C", "5", tipo="contador", id="c1")]
        b = [Macro("C", "5", tipo="contador", id="c1")]
    else:
        a = [Macro("A", "1", "aaa")]
        b = [Macro("B", "", "bbb")]
    return Config(Settings(), {"a": MacroSet("a", "A", Scope(), a),
                               "b": MacroSet("b", "B", Scope(), b)})


def test_tecla_nao_executa_macro_de_outro_conjunto(fake):
    e = Engine(fake)
    e.set_config(_two_sets())
    e.set_active_set("a")
    act = e._active
    e.set_active_set("b")                        # mudou entre a tecla e o arranque
    assert e._start(act, 0, TARGET, "tecla") is False
    wait_idle(e)
    assert fake.log == []


def test_suspensao_entre_verificacao_e_arranque(engine, fake):
    act = engine._active
    engine.set_suspended(True)
    assert engine._start(act, 0, TARGET, "tecla") is False
    assert fake.log == []


def test_contador_premido_ao_mudar_de_conjunto_nao_conta(fake):
    e = Engine(fake)
    e.set_config(_two_sets(counter=True))
    e.set_active_set("a")
    got = _events(e)
    assert e.handle_key(down("5")) is True
    e.set_active_set("b")                        # mesmo id de contador no outro conjunto
    assert e.handle_key(up("5")) is True
    assert [p for ev, p in got if ev == "counter"] == []
    e.handle_key(down("5")); e.handle_key(up("5"))
    c = [p for ev, p in got if ev == "counter"]
    assert len(c) == 1 and c[0]["set_id"] == "b"


def test_modificadores_premidos_alem_do_prazo_cancelam(engine, fake, monkeypatch):
    from macropad.core.engine import CANCEL_MODIFIERS, Execution
    monkeypatch.setattr(Execution, "MOD_WAIT", 0.1)
    got = _events(engine)
    fake.mods = frozenset({"Ctrl"})
    assert engine.trigger(1)[0] is True
    wait_idle(engine)
    assert fake.log == []                        # nada enviado com Ctrl premido
    fin = [p for ev, p in got if ev == "finished"]
    assert fin and fin[0]["cancelled"] == CANCEL_MODIFIERS


def test_alternancias_simultaneas_da_suspensao(engine):
    def flip():
        for _ in range(2000):
            engine.toggle_suspended()
    ts = [threading.Thread(target=flip) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert engine.suspended is False             # 4000 inversões: volta ao início


def test_encerrar_com_execucao_ainda_nao_iniciada(engine, fake):
    from macropad.core.engine import Execution
    act = engine._active
    exe = Execution(act.plans[0], TARGET, fake, engine._finished)
    engine._running = exe                        # publicada, thread por arrancar
    engine.shutdown()                            # não pode lançar RuntimeError
    assert exe.cancel_reason


def test_reconstrucao_do_conjunto_fora_do_lock(engine, monkeypatch):
    """Revisão Codex (suspeita): analisar os comandos não pode segurar o lock
    que o hook usa para iniciar macros."""
    import macropad.core.engine as eng_mod
    seen = []
    real = eng_mod.parse_action

    def lock_held_elsewhere() -> bool:
        res = []
        def probe():
            ok = engine._lock.acquire(blocking=False)
            if ok:
                engine._lock.release()
            res.append(not ok)
        t = threading.Thread(target=probe)
        t.start()
        t.join()
        return res[0]

    def spy(text):
        seen.append(lock_held_elsewhere())
        return real(text)
    monkeypatch.setattr(eng_mod, "parse_action", spy)
    from macropad.core.model import Macro
    engine.set_config(make_config([Macro("A", "1", "abc"), Macro("B", "2", "x")]))
    engine.set_active_set("teste")
    assert seen and not any(seen)
    assert engine.trigger(0)[0] is True
    wait_idle(engine)


# ------------------------------------------------- quinta revisão do Codex
def test_colar_revalida_a_janela_antes_do_ctrl_v(fake):
    """A preparação da área de transferência pode demorar; se a janela mudar
    nesse intervalo, não se cola na nova janela."""
    from macropad.core.engine import CANCEL_WINDOW
    from macropad.core.model import Macro, Settings
    st = Settings()
    st.modo_texto = "colar"
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "abc{Enter}")], settings=st))
    got = _events(e)

    def switch():
        fake.fg = OTHER                       # o utilizador muda de janela
    fake.before_paste = switch
    assert e.trigger(0)[0] is True
    wait_idle(e)
    assert fake.log == []
    fin = [p for ev, p in got if ev == "finished"]
    assert fin[0]["cancelled"] == CANCEL_WINDOW


def test_tecla_nao_se_perde_se_o_retrato_mudar(fake, monkeypatch):
    """Se o arranque for recusado (retrato obsoleto), a tecla não é suprimida."""
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "abc")]))
    monkeypatch.setattr(e, "_start", lambda *a, **k: False)
    assert e.handle_key(down("1")) is False      # passa para a aplicação
    assert e.handle_key(up("1")) is False
    assert fake.log == []


def test_decisao_e_arranque_sob_o_mesmo_lock(fake, monkeypatch):
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "abc")]))
    held = []
    real_start = e._start

    def spy(*a, **k):
        ok = e._lock.acquire(blocking=False)     # RLock: mesma thread → já detido
        held.append(ok and e._lock._is_owned())
        if ok:
            e._lock.release()
        return real_start(*a, **k)
    monkeypatch.setattr(e, "_start", spy)
    assert e.handle_key(down("1")) is True
    wait_idle(e)
    assert held == [True]


def test_contador_por_id_so_no_mesmo_conjunto(fake):
    e = Engine(fake)
    e.set_config(_two_sets(counter=True))
    e.set_active_set("a")
    got = _events(e)
    assert e.counter_press_id("b", "c1", long_press=False)[0] is False
    assert e.counter_press_id("a", "c1", long_press=False)[0] is True
    assert [p["set_id"] for ev, p in got if ev == "counter"] == ["a"]


def test_backends_seguem_o_contrato_da_plataforma():
    """Revisão Codex: o Protocol declara todos os parâmetros que o motor usa
    (``still_ok``), e cada backend aceita a mesma assinatura."""
    import inspect
    from macropad.core.engine import PlatformAPI
    from macropad.platform.dummy import DummyPlatform
    from tests.conftest import FakePlatform
    proto = inspect.signature(PlatformAPI.send_text)
    assert "still_ok" in proto.parameters
    assert proto.parameters["still_ok"].default is None
    backends = [DummyPlatform, FakePlatform]
    try:
        from macropad.platform.windows import WindowsPlatform
        backends.append(WindowsPlatform)
    except Exception:            # noqa: BLE001 - só existe no Windows
        pass
    for cls in backends:
        sig = inspect.signature(cls.send_text)
        assert list(sig.parameters) == list(proto.parameters), cls
        assert sig.parameters["still_ok"].default is None, cls


def test_contador_avisa_inicio_reposicao_e_fim_da_pressao(fake):
    """A interface recebe o início (com a duração), a reposição e o fim da
    pressão, para mostrar o progresso no botão."""
    import time
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1",
                                    pressao_longa_ms=200)]))
    got = _events(e)
    e.handle_key(down("5")); e.handle_key(up("5"))            # toque curto
    e.handle_key(down("5")); time.sleep(0.3); e.handle_key(up("5"))
    holds = [(p["phase"], p.get("ms")) for ev, p in got if ev == "counter_hold"]
    assert holds == [("start", 200), ("end", None), ("start", 200), ("reset", None),
                     ("end", None)]


def test_contador_suspenso_durante_a_pressao_nao_repoe(fake):
    import time
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro("C", "5", tipo="contador", id="c1",
                                    pressao_longa_ms=200)]))
    got = _events(e)
    e.handle_key(down("5"))
    e.set_suspended(True)
    time.sleep(0.3)
    e.handle_key(up("5"))
    assert [p for ev, p in got if ev == "counter"] == []


def test_teclas_multimedia_suspensas_ou_fora_do_ambito_passam(fake):
    """Uma macro na tecla Reproduzir/Pausa: ativa, a tecla executa a macro e
    é suprimida; suspensa ou fora do âmbito, a tecla segue para o sistema."""
    from macropad.core.model import Macro, Scope
    e = Engine(fake)
    e.set_config(make_config([Macro("P", "MediaPlayPause", "olá")],
                             scope=Scope("aplicacoes", ["editor.exe"])))
    assert e.handle_key(down("MediaPlayPause")) is True
    e.handle_key(up("MediaPlayPause"))
    wait = __import__("time").monotonic() + 2
    while e.running is not None and __import__("time").monotonic() < wait:
        __import__("time").sleep(0.01)
    e.set_suspended(True)
    assert e.handle_key(down("MediaNext")) is False
    assert e.handle_key(down("MediaPlayPause")) is False         # suspenso: normal
    e.handle_key(up("MediaPlayPause"))
    e.set_suspended(False)
    fake.fg = OTHER
    assert e.handle_key(down("MediaPlayPause")) is False         # fora do âmbito: normal


def test_botao_do_painel_envia_tecla_multimedia(fake):
    """Uma macro só com {MediaPlayPause}: o botão do painel pressiona a tecla."""
    import time
    from macropad.core.model import Macro
    e = Engine(fake)
    e.set_config(make_config([Macro("Play", "", "{MediaPlayPause}")]))
    ok, why = e.trigger(0)
    assert ok, why
    end = time.monotonic() + 2
    while e.running is not None and time.monotonic() < end:
        time.sleep(0.01)
    assert fake.log == [("key", "MediaPlayPause")]


def test_ctrl_premida_durante_um_delay_nao_combina_com_o_enter(fake, monkeypatch):
    """Revisão Codex: Ctrl premida durante {Delay} já não faz o {Enter}
    seguinte sair como Ctrl+Enter. Se for largada a tempo, a macro continua;
    se continuar premida, a macro é cancelada sem enviar."""
    import threading
    import time
    from macropad.core.engine import CANCEL_MODIFIERS, Execution
    from macropad.core.model import Macro
    monkeypatch.setattr(Execution, "MOD_WAIT", 0.4)
    sent_mods = []
    fake.on_send = lambda ev: sent_mods.append((ev, fake.mods))
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Delay:150}{Enter}b")]))
    # 1) Ctrl premida durante o delay e largada 0,2 s depois: espera e continua
    assert e.trigger(0)[0]
    time.sleep(0.05)
    fake.mods = frozenset({"Ctrl"})
    threading.Timer(0.3, lambda: setattr(fake, "mods", frozenset())).start()
    wait_idle(e)
    assert fake.typed() == "a{Enter}b"
    assert all(m == frozenset() for _, m in sent_mods)       # nada saiu com Ctrl
    # 2) Ctrl premida até ao fim: cancela antes do Enter
    fake.log.clear()
    sent_mods.clear()
    got = _events(e)
    assert e.trigger(0)[0]
    time.sleep(0.05)
    fake.mods = frozenset({"Ctrl"})
    wait_idle(e)
    fake.mods = frozenset()
    assert fake.typed() == "a"
    fin = [p for ev, p in got if ev == "finished"]
    assert fin and fin[0]["cancelled"] == CANCEL_MODIFIERS


def test_colar_espera_pelos_modificadores_antes_do_ctrl_v(fake, monkeypatch):
    from macropad.core.engine import CANCEL_MODIFIERS, Execution
    from macropad.core.model import Macro, Settings
    monkeypatch.setattr(Execution, "MOD_WAIT", 0.1)
    # Alt premida enquanto se prepara a área de transferência
    fake.before_paste = lambda: setattr(fake, "mods", frozenset({"Alt"}))
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "olá")], settings=Settings(modo_texto="colar")))
    got = _events(e)
    assert e.trigger(0)[0]
    wait_idle(e)
    assert fake.log == []
    fin = [p for ev, p in got if ev == "finished"]
    assert fin and fin[0]["cancelled"] == CANCEL_MODIFIERS


def test_janela_revalidada_depois_de_esperar_pelos_modificadores(fake):
    """Mudar de janela enquanto se espera que Ctrl seja largado não pode
    enviar o passo seguinte para a nova janela."""
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "a{Enter}b")]))
    got = _events(e)

    def hold_ctrl(ev):
        if ev == ("text", "a"):
            fake.mods = CTRL                  # o utilizador prime Ctrl...
    fake.on_send = hold_ctrl

    def mods_down():
        if fake.mods:
            fake.fg = OTHER                   # ...e muda de janela antes de o largar
            fake.mods = frozenset()
            return CTRL
        return frozenset()
    fake.modifiers_down = mods_down
    assert e.trigger(0)[0] is True
    wait_idle(e)
    assert fake.typed() == "a"
    assert ("key", "Enter") not in fake.log
    fin = [p for ev, p in got if ev == "finished"]
    assert fin[0]["cancelled"] == CANCEL_WINDOW


def test_keyup_perdido_nao_engole_a_pressao_seguinte(fake):
    e = Engine(fake)
    e.set_config(make_config([Macro("A", "1", "x")]))
    agora = [100.0]
    e._clock = lambda: agora[0]
    assert e.handle_key(down("1")) is True
    wait_idle(e)
    agora[0] += 0.5
    assert e.handle_key(down("1")) is True           # auto-repetição: não repete
    wait_idle(e)
    assert fake.typed() == "x"
    agora[0] += 10                                   # o keyup perdeu-se
    assert e.handle_key(down("1")) is True
    wait_idle(e)
    assert fake.typed() == "xx"
