"""Motor de macros: decide que teclas suprimir, executa macros e gere a
suspensão. Não depende do Qt nem do Windows; recebe uma implementação de
``PlatformAPI``.

Threads:
* ``handle_key`` é chamado pela thread do hook de teclado e tem de ser rápido
  (o Windows remove hooks que demoram demasiado). Nunca bloqueia: a execução
  corre numa thread própria.
* ``trigger`` é chamado pela interface (painel).
* Os ouvintes (``add_listener``) são chamados a partir de qualquer thread; a
  interface reencaminha-os para a thread principal.
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol

from ..i18n import tr
from .commands import DelayStep, KeyStep, Step, TextStep, parse_action
from .keys import Binding, KeyBindingError, parse_binding
from .model import Config, MacroSet, Settings, scope_allows

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------
# Interface com o sistema operativo
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class WindowInfo:
    handle: int
    pid: int
    exe: str          # caminho completo do executável ("" se desconhecido)


class PlatformAPI(Protocol):
    def foreground(self) -> Optional[WindowInfo]: ...
    def own_pid(self) -> int: ...
    def send_text(self, text: str, mode: str,
                  still_ok: Optional[Callable[[], bool]] = None) -> None:
        """Envia ``text`` («escrever» ou «colar»). No modo «colar», chama
        ``still_ok`` depois de preparar a área de transferência e mesmo antes
        do Ctrl+V; se devolver False, não cola."""
        ...
    def send_key(self, key: str) -> None: ...
    def modifiers_down(self) -> frozenset[str]: ...


@dataclass(frozen=True)
class KeyEvent:
    key: Optional[str]                 # nome canónico (None = tecla não mapeada)
    down: bool
    mods: frozenset[str] = frozenset()
    ours: bool = False                 # gerado pelo próprio Macropad
    is_modifier: bool = False


# --------------------------------------------------------------------------
# Execução
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class MacroPlan:
    """Cópia imutável do necessário para executar (não muda com recarregamentos)."""
    title: str
    steps: tuple[Step, ...]
    repeat: int
    interval_ms: int
    text_mode: str


CANCEL_SUSPEND = "suspensão"
CANCEL_WINDOW = "mudança de janela"
CANCEL_SHUTDOWN = "saída"
CANCEL_MODIFIERS = "modificadores premidos"


class Execution:
    POLL = 0.03            # granularidade das esperas (verifica janela/cancelamento)
    CHUNK = 24             # caracteres por envio no modo "escrever"
    MOD_WAIT = 1.5         # espera máxima pela libertação de Ctrl/Alt/Shift/Win

    def __init__(self, plan: MacroPlan, target: WindowInfo, platform: PlatformAPI,
                 on_done: Callable[["Execution"], None]):
        self.plan = plan
        self.target = target
        self.platform = platform
        self._on_done = on_done
        self._cancel = threading.Event()
        self.cancel_reason: Optional[str] = None
        self.error: Optional[BaseException] = None
        self.completed_steps = 0
        self.completed_reps = 0
        self.index = -1
        self.thread = threading.Thread(target=self._run, name="MacroExecution", daemon=True)

    def start(self) -> None:
        self.thread.start()

    def cancel(self, reason: str) -> None:
        if not self._cancel.is_set():
            self.cancel_reason = reason
            self._cancel.set()

    @property
    def cancelled(self) -> bool:
        return self._cancel.is_set()

    def _same_window(self) -> bool:
        fg = self.platform.foreground()
        return fg is not None and fg.handle == self.target.handle

    def _check(self) -> bool:
        """True se pode continuar."""
        if self._cancel.is_set():
            return False
        if not self._same_window():
            self.cancel(CANCEL_WINDOW)
            return False
        return True

    def _sleep(self, ms: int) -> bool:
        end = time.monotonic() + ms / 1000.0
        while True:
            if not self._check():
                return False
            left = end - time.monotonic()
            if left <= 0:
                return True
            if self._cancel.wait(min(self.POLL, left)):
                return False

    def _wait_modifiers(self) -> bool:
        """Espera que os modificadores sejam largados (até MOD_WAIT). Se
        continuarem premidos, cancela: um {Enter} sairia como Ctrl+Enter.

        Chamado antes de cada envio, e não só no início: Ctrl premida durante
        um {Delay} faria o envio seguinte sair como atalho."""
        end = time.monotonic() + self.MOD_WAIT
        while self.platform.modifiers_down():
            if time.monotonic() >= end:
                self.cancel(CANCEL_MODIFIERS)
                return False
            if self._cancel.wait(0.015):
                return False
        return not self._cancel.is_set()

    def _ready_to_send(self) -> bool:
        """Nenhum modificador premido (espera um pouco) e janela ainda certa.

        A janela confirma-se *depois* da espera pelos modificadores: o
        utilizador pode mudar de janela enquanto ainda tem Ctrl/Alt/Shift
        premidos, e o envio seguinte iria para a nova aplicação."""
        return self._check() and self._wait_modifiers() and self._check()

    def _run(self) -> None:
        try:
            if not self._wait_modifiers():
                return
            for rep in range(self.plan.repeat):
                if rep > 0 and not self._sleep(self.plan.interval_ms):
                    return
                for step in self.plan.steps:
                    if isinstance(step, DelayStep):
                        if not self._check():
                            return
                    elif not self._ready_to_send():
                        return
                    if isinstance(step, TextStep):
                        if self.plan.text_mode == "colar":
                            # Preparar a área de transferência pode demorar
                            # (outra aplicação pode tê-la aberta): a janela é
                            # confirmada outra vez mesmo antes do Ctrl+V.
                            self.platform.send_text(step.text, "colar",
                                                    still_ok=self._ready_to_send)
                            if not self._check():
                                return
                        else:
                            t = step.text
                            for i in range(0, len(t), self.CHUNK):
                                if i and not self._ready_to_send():
                                    return
                                self.platform.send_text(t[i:i + self.CHUNK], "escrever")
                    elif isinstance(step, KeyStep):
                        self.platform.send_key(step.key)
                    elif isinstance(step, DelayStep):
                        if not self._sleep(step.ms):
                            return
                    self.completed_steps += 1
                self.completed_reps += 1
        except BaseException as e:      # noqa: BLE001 - reportado ao ouvinte
            self.error = e
            log.exception("erro durante a execução da macro")
        finally:
            self._on_done(self)

    def join(self, timeout: Optional[float] = None) -> None:
        self.thread.join(timeout)


# --------------------------------------------------------------------------
# Motor
# --------------------------------------------------------------------------
@dataclass
class _ActiveSet:
    ms: MacroSet
    bindings: dict[Binding, int] = field(default_factory=dict)
    plans: list[Optional[MacroPlan]] = field(default_factory=list)
    counters: dict[Binding, int] = field(default_factory=dict)   # tecla -> índice


@dataclass
class _CounterHold:
    """Pressão em curso na tecla de um contador."""
    set_id: str
    counter_id: str
    t0: float
    long_ms: int
    reset_done: bool = False
    timer: Optional[threading.Timer] = None


class Engine:
    def __init__(self, platform: PlatformAPI):
        self.platform = platform
        self._lock = threading.RLock()
        self._config: Optional[Config] = None
        self._settings = Settings()
        self._active: Optional[_ActiveSet] = None
        self._active_id = ""
        self._suspended = False
        self._clock = time.monotonic
        self._last_down: dict[str, float] = {}
        self._hotkey: Optional[Binding] = None
        self._panel_key: Optional[Binding] = None
        # tecla -> pressão em curso na tecla de um contador
        self._counter_down: dict[str, _CounterHold] = {}
        self._running: Optional[Execution] = None
        self._held: set[str] = set()        # teclas cujo keydown foi suprimido
        self._passed: set[str] = set()      # teclas premidas que passaram normalmente
        self.capture_mode = False           # a interface está a capturar uma tecla
        self._last_reason = ""
        self._listeners: list[Callable[[str, dict], None]] = []

    # ------------------------------------------------------------ ouvintes
    def add_listener(self, fn: Callable[[str, dict], None]) -> None:
        self._listeners.append(fn)

    def _emit(self, event: str, **payload) -> None:
        for fn in list(self._listeners):
            try:
                fn(event, payload)
            except Exception:
                log.exception("erro num ouvinte do motor")

    # ---------------------------------------------------------- configuração
    def set_config(self, config: Config) -> None:
        """Aplica uma configuração. Não altera o estado ativo/suspenso; uma
        execução em curso continua com o plano com que começou."""
        # Tudo o que é demorado (analisar comandos) faz-se fora do lock: o hook
        # pode precisar dele para iniciar uma macro e não deve ficar à espera.
        try:
            hotkey = parse_binding(config.settings.tecla_suspensao)
        except KeyBindingError:
            hotkey = None
        try:
            pk = config.settings.tecla_painel
            panel_key = parse_binding(pk) if pk else None
        except KeyBindingError:
            panel_key = None
        for attempt in range(3):
            seen = self._active_id
            sid = seen
            if sid not in config.sets:
                ordered = config.ordered_sets()
                sid = ordered[0].id if ordered else ""
            act = self._build_active(config, sid)
            with self._lock:
                if self._active_id != seen and attempt < 2:
                    continue          # mudou de conjunto entretanto: refaz
                if self._active_id != seen:
                    sid = self._active_id if self._active_id in config.sets else sid
                    act = self._build_active(config, sid)
                self._config = config
                self._settings = config.settings
                self._hotkey = hotkey
                self._panel_key = panel_key
                self._active_id = sid
                self._active = act
                break
        self._emit("config")

    def _build_active(self, cfg: Optional[Config], set_id: str) -> Optional["_ActiveSet"]:
        """Retrato executável do conjunto ``set_id`` (sem efeitos no motor)."""
        if not cfg or set_id not in cfg.sets:
            return None
        ms = cfg.sets[set_id]
        settings = cfg.settings
        act = _ActiveSet(ms)
        for i, m in enumerate(ms.macros):
            if m.arquivada or m.is_space:   # arquivadas e espaços: nada a executar
                act.plans.append(None)
                continue
            if m.is_counter:
                act.plans.append(None)
                if m.tecla:
                    try:
                        act.counters.setdefault(parse_binding(m.tecla), i)
                    except KeyBindingError:
                        pass
                continue
            try:
                steps = tuple(parse_action(m.texto))
            except ValueError:
                steps = ()
            act.plans.append(MacroPlan(m.display_title(), steps, m.repeticoes,
                                       m.intervalo_ms, settings.modo_texto)
                             if steps else None)
            if steps and m.tecla:
                try:
                    act.bindings.setdefault(parse_binding(m.tecla), i)
                except KeyBindingError:
                    pass
        return act

    @property
    def settings(self) -> Settings:
        return self._settings

    @property
    def active_set_id(self) -> str:
        return self._active_id

    @property
    def active_set(self) -> Optional[MacroSet]:
        a = self._active
        return a.ms if a else None

    def set_active_set(self, set_id: str) -> None:
        cfg = self._config
        act = self._build_active(cfg, set_id)      # fora do lock
        with self._lock:
            if self._config is not cfg:            # a configuração mudou: refaz aqui
                act = self._build_active(self._config, set_id)
            if self._config and set_id in self._config.sets:
                self._active_id = set_id
                self._active = act
        self._emit("active_set", set_id=self._active_id)

    # ------------------------------------------------------------ suspensão
    @property
    def suspended(self) -> bool:
        return self._suspended

    def set_suspended(self, value: bool) -> None:
        self._change_suspended(lambda _cur: value)

    def toggle_suspended(self) -> None:
        # ler e inverter sob o mesmo lock: duas alternâncias simultâneas
        # (tecla e interface) dão duas inversões, não uma
        self._change_suspended(lambda cur: not cur)

    def _change_suspended(self, new_value: Callable[[bool], bool]) -> None:
        with self._lock:
            value = new_value(self._suspended)
            changed = value != self._suspended
            self._suspended = value
            run = self._running
        if value and run is not None:
            run.cancel(CANCEL_SUSPEND)
        if changed:
            self._emit("suspended", suspended=value)

    # ------------------------------------------------------------- execução
    @property
    def running(self) -> Optional[Execution]:
        return self._running

    def _target_ok(self, fg: Optional[WindowInfo]) -> tuple[bool, str]:
        """(ok, motivo traduzido). ``self._last_reason`` guarda o código."""
        if fg is None:
            self._last_reason = "no_window"
            return False, tr("eng.no_window")
        if fg.pid == self.platform.own_pid():
            self._last_reason = "own"
            return False, tr("eng.own_window")
        act = self._active
        if act is None:
            self._last_reason = "no_set"
            return False, tr("eng.no_set")
        if not scope_allows(act.ms.ambito, fg.exe):
            self._last_reason = "scope"
            name = fg.exe.replace("/", "\\").rsplit("\\", 1)[-1] or "?"
            return False, tr("eng.out_of_scope", app=name)
        self._last_reason = ""
        return True, ""

    def status(self) -> tuple[str, str]:
        """Estado para o painel: (código, descrição).
        código ∈ {"suspenso", "ativo", "fora", "executar"}"""
        if self._suspended:
            return "suspenso", tr("eng.status_suspended")
        run = self._running           # uma só leitura: pode terminar entretanto
        if run is not None:
            return "executar", tr("eng.status_running", title=run.plan.title)
        ok, why = self._target_ok(self.platform.foreground())
        if ok or self._last_reason == "own":
            return "ativo", tr("eng.status_active")
        return "fora", why[0].upper() + why[1:]

    def _start(self, act: "_ActiveSet", index: int, target: WindowInfo, source: str) -> bool:
        """Inicia a macro ``index`` do retrato ``act`` do conjunto, obtido no
        início do evento. Sob o lock confirma que não houve entretanto
        suspensão, mudança de conjunto/configuração ou outra execução."""
        with self._lock:
            if self._running is not None or self._suspended:
                return False         # ignora disparos durante uma execução
            if act is None or self._active is not act:
                return False         # o conjunto mudou entre a tecla e o arranque
            if not (0 <= index < len(act.plans)) or act.plans[index] is None:
                return False
            plan = act.plans[index]
            exe = Execution(plan, target, self.platform, self._finished)
            exe.index = index
            self._running = exe
        self._emit("started", title=plan.title, index=index, source=source)
        exe.start()
        return True

    def _finished(self, exe: Execution) -> None:
        with self._lock:
            if self._running is exe:
                self._running = None
        self._emit("finished", title=exe.plan.title, cancelled=exe.cancel_reason,
                   error=str(exe.error) if exe.error else None)

    def trigger(self, index: int, source: str = "painel") -> tuple[bool, str]:
        """Executa a macro ``index`` do conjunto ativo (painel)."""
        if self._suspended:
            return False, tr("eng.suspended")
        act = self._active
        if act is None or not (0 <= index < len(act.ms.macros)):
            return False, tr("eng.not_run")       # índice inválido (inclui negativos)
        if act.ms.macros[index].arquivada:
            return False, tr("eng.archived")
        if act.plans[index] is None:
            return False, tr("eng.empty")
        fg = self.platform.foreground()
        ok, why = self._target_ok(fg)
        if not ok:
            return False, why
        if self._running is not None:
            return False, tr("eng.busy")
        assert fg is not None
        return (True, "") if self._start(act, index, fg, source) else (False, tr("eng.not_run"))

    # ------------------------------------------------------------ contadores
    def counter_index(self, counter_id: str) -> Optional[int]:
        """Índice atual do contador ativo com este id (ou None)."""
        act = self._active
        if act is None:
            return None
        for i, m in enumerate(act.ms.macros):
            if m.is_counter and not m.arquivada and m.id == counter_id:
                return i
        return None

    def begin_counter_hold(self, token: str, set_id: str, counter_id: str,
                           long_ms: int) -> None:
        """Começa a pressão de uma tecla de contador (``token`` identifica a
        tecla). Toque curto soma ao largar; ao fim de ``long_ms`` com a tecla
        ainda premida, repõe nesse momento, uma única vez."""
        hold = _CounterHold(set_id, counter_id, time.monotonic(), long_ms)
        hold.timer = threading.Timer(long_ms / 1000, self._counter_long_elapsed,
                                     (token, hold))
        hold.timer.daemon = True
        with self._lock:
            old = self._counter_down.pop(token, None)
            if old is not None and old.timer is not None:
                old.timer.cancel()
            self._counter_down[token] = hold
        hold.timer.start()
        self._emit("counter_hold", set_id=set_id, id=counter_id, phase="start", ms=long_ms)

    def end_counter_hold(self, token: str) -> tuple[bool, str]:
        """A tecla ``token`` foi largada. Devolve o resultado do toque curto
        (ou ``(True, "")`` se a pressão já tinha reposto, ou se não havia
        pressão)."""
        with self._lock:
            hold = self._counter_down.pop(token, None)
            if hold is None:
                return True, ""
            done = hold.reset_done
            hold.reset_done = True          # o temporizador já não faz nada
        if hold.timer is not None:
            hold.timer.cancel()
        result = (True, "")
        if not done:
            # Revalida ao largar: a suspensão, o âmbito, o conjunto ou o próprio
            # contador podem ter mudado desde que a tecla foi premida. O tempo
            # cobre o caso raro de largar no instante em que o temporizador
            # ainda não correu.
            result = self.counter_press_id(hold.set_id, hold.counter_id,
                                           held_s=time.monotonic() - hold.t0)
        self._emit("counter_hold", set_id=hold.set_id, id=hold.counter_id, phase="end")
        return result

    def cancel_counter_holds(self, prefix: str) -> None:
        """Esquece as pressões cujas teclas começam por ``prefix`` (sem contar)."""
        with self._lock:
            gone = [t for t in self._counter_down if t.startswith(prefix)]
            holds = [self._counter_down.pop(t) for t in gone]
        for h in holds:
            h.reset_done = True
            if h.timer is not None:
                h.timer.cancel()
            self._emit("counter_hold", set_id=h.set_id, id=h.counter_id, phase="end")

    def _counter_long_elapsed(self, key: str, hold: _CounterHold) -> None:
        """O tempo da pressão longa passou com a tecla ainda premida: repõe já,
        uma única vez (manter premida não volta a repor)."""
        with self._lock:
            if self._counter_down.get(key) is not hold or hold.reset_done:
                return
            hold.reset_done = True
            ok, _why = self.counter_press_id(hold.set_id, hold.counter_id, long_press=True)
        if ok:
            self._emit("counter_hold", set_id=hold.set_id, id=hold.counter_id,
                       phase="reset")

    def counter_press_id(self, set_id: str, counter_id: str, *,
                         held_s: Optional[float] = None,
                         long_press: bool = False) -> tuple[bool, str]:
        """Aciona o contador ``counter_id`` só se ``set_id`` ainda for o
        conjunto ativo. Verificação e operação sob o lock, com o mesmo retrato
        (conjuntos duplicados partilham ids de contador). Com ``held_s``, a
        pressão longa é decidida pelo tempo da pressão."""
        with self._lock:
            act = self._active
            if act is None or act.ms.id != set_id:
                return False, tr("eng.not_run")
            idx = self.counter_index(counter_id)
            if idx is None:
                return False, tr("eng.not_run")
            if held_s is not None:
                long_press = held_s * 1000 >= act.ms.macros[idx].pressao_longa_ms
            return self.counter_press(idx, long_press)

    def counter_allowed(self) -> tuple[bool, str]:
        """Os contadores podem ser usados agora? Respeitam a suspensão e o
        âmbito; ao contrário das macros de texto, funcionam também com uma
        janela do próprio Macropad em primeiro plano (não escrevem nada)."""
        if self._suspended:
            return False, tr("eng.suspended")
        act = self._active
        if act is None:
            return False, tr("eng.no_set")
        fg = self.platform.foreground()
        if fg is not None and fg.pid == self.platform.own_pid():
            return True, ""
        return self._target_ok(fg)

    def counter_for(self, binding: Binding) -> Optional[int]:
        """Índice do contador ativo associado a esta tecla (ou None)."""
        act = self._active
        if act is None:
            return None
        idx = act.counters.get(binding)
        if idx is None and binding.mods and self._settings.modificadores == "ignorar":
            idx = act.counters.get(Binding(binding.key))
        return idx

    def counter_press(self, index: int, long_press: bool) -> tuple[bool, str]:
        """Contador acionado (painel, tecla ou janela do Macropad): toque curto
        soma o incremento, pressão longa repõe o valor."""
        with self._lock:
            ok, why = self.counter_allowed()
            if not ok:
                return False, why
            act = self._active
            if not (0 <= index < len(act.ms.macros)):
                return False, tr("eng.not_run")
            m = act.ms.macros[index]
            if not m.is_counter or m.arquivada:
                return False, tr("eng.not_run")
            payload = dict(set_id=act.ms.id, id=m.id, index=index,
                           action="reset" if long_press else "inc",
                           step=m.incremento, value=m.reposicao)
        self._emit("counter", **payload)
        return True, ""

    def shutdown(self) -> None:
        for hold in list(self._counter_down.values()):
            if hold.timer is not None:
                hold.timer.cancel()
        run = self._running
        if run:
            run.cancel(CANCEL_SHUTDOWN)
            # a thread pode ainda não ter arrancado (publicada em _running
            # antes de start()); aí o cancelamento basta
            if run.thread.ident is not None:
                run.join(1.0)

    # ------------------------------------------------------- hook de teclado
    # A auto-repetição chega em intervalos de cerca de 1 s no máximo. Um keydown
    # mais afastado do anterior é uma pressão nova cujo keyup se perdeu (janela
    # elevada, ecrã de bloqueio...).
    REPEAT_GAP = 2.0

    def _forget_press(self, key: str) -> None:
        with self._lock:
            hold = self._counter_down.pop(key, None)     # só esta tecla (F1 ≠ F10)
        if hold is not None:
            hold.reset_done = True
            if hold.timer is not None:
                hold.timer.cancel()
            self._emit("counter_hold", set_id=hold.set_id, id=hold.counter_id, phase="end")
        self._held.discard(key)
        self._passed.discard(key)

    def handle_key(self, ev: KeyEvent) -> bool:
        """Devolve True se o evento deve ser suprimido."""
        if ev.ours or ev.key is None or ev.is_modifier:
            return False
        key = ev.key
        if ev.down:
            now = self._clock()
            last = self._last_down.get(key)
            self._last_down[key] = now
            if last is not None and now - last > self.REPEAT_GAP:
                self._forget_press(key)
        else:
            self._last_down.pop(key, None)
        if not ev.down:
            if key in self._counter_down:
                self._held.discard(key)
                self.end_counter_hold(key)
                return True
            if key in self._held:
                self._held.discard(key)
                return True
            self._passed.discard(key)
            return False

        # Auto-repetição de uma tecla já premida: mantém a decisão inicial.
        if key in self._held:
            return True
        if key in self._passed:
            return False

        if self.capture_mode:
            self._passed.add(key)
            return False

        hk = self._hotkey
        if hk is not None and hk.key == key and hk.mods == ev.mods:
            self._held.add(key)
            self.toggle_suspended()
            return True
        pk = self._panel_key
        if pk is not None and pk.key == key and pk.mods == ev.mods:
            self._held.add(key)
            self._emit("toggle_panel")
            return True

        # A decisão (suprimir ou deixar passar) e o arranque são feitos com o
        # mesmo retrato do motor, sob o lock: uma alteração de configuração ou
        # de conjunto vinda da interface não se pode intercalar e fazer perder a
        # tecla. É curto: só consultas a dicionários (os planos são construídos
        # fora do lock).
        with self._lock:
            return self._decide_down(ev, key)

    def _decide_down(self, ev: KeyEvent, key: str) -> bool:
        if self._suspended:
            self._passed.add(key)
            return False

        act = self._active
        if act is None:
            self._passed.add(key)
            return False
        b = Binding(key, ev.mods)
        idx = act.bindings.get(b)
        if idx is None and ev.mods and self._settings.modificadores == "ignorar":
            idx = act.bindings.get(Binding(key))
        if idx is None:
            cidx = act.counters.get(b)
            if cidx is None and ev.mods and self._settings.modificadores == "ignorar":
                cidx = act.counters.get(Binding(key))
            if cidx is not None and self._target_ok(self.platform.foreground())[0]:
                # contador: toque curto soma (no keyup); manter premida repõe
                # quando passa o tempo da pressão longa, sem esperar pelo keyup
                m = act.ms.macros[cidx]
                self._held.add(key)
                self.begin_counter_hold(key, act.ms.id, m.id, m.pressao_longa_ms)
                return True
            self._passed.add(key)
            return False

        fg = self.platform.foreground()
        ok, _why = self._target_ok(fg)
        if not ok:
            self._passed.add(key)
            return False

        assert fg is not None
        if self._start(act, idx, fg, "tecla") or self._running is not None:
            # iniciou, ou já há uma execução (disparos durante ela são ignorados)
            self._held.add(key)
            return True
        self._passed.add(key)
        return False
