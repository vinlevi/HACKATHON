"""tela_gravacao.py - janela "AnFast - Nova anamnese" com cronômetro.

Como usar no seu interface.py (dentro da classe App):

    from tela_gravacao import TelaGravacao

    def comecar_anamnese(self):
        TelaGravacao(
            self,                                   # janela principal
            ao_iniciar=SUA_FUNCAO_QUE_COMECA_A_GRAVAR,
            ao_parar=SUA_FUNCAO_QUE_PARA_E_TRANSCREVE,   # deve retornar o resultado
            ao_concluir=self.receber_transcricao,   # recebe o que ao_parar retornou
            iniciar_automaticamente=False,          # True = começa a gravar ao abrir
        )

    def receber_transcricao(self, resultado):
        print(resultado)   # aqui você usa o resultado (mostrar, salvar etc.)

Para ver a tela funcionando sozinha, sem o back end:  python tela_gravacao.py
"""
import queue
import threading
import time
import tkinter as tk

VERMELHO = "#C8282E"
VERMELHO_CLARO = "#E8A0A4"
ROSA = "#FBE9E9"
ROSA_PISCA = "#F4C4C6"
ESCURO = "#222222"
CINZA = "#6B6B6B"
CINZA_CLARO = "#B5B5B5"
FONTE = "Segoe UI"
LARGURA, ALTURA = 360, 560


def _retangulo_arredondado(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class _Botao(tk.Canvas):
    """Botão vermelho arredondado."""

    def __init__(self, master, texto, comando, largura=300, altura=48):
        super().__init__(master, width=largura, height=altura, bg="white",
                         highlightthickness=0, cursor="hand2")
        self.comando = comando
        self.ativo = True
        self.forma = _retangulo_arredondado(self, 2, 2, largura - 2, altura - 2, 12,
                                            fill=VERMELHO, outline=VERMELHO)
        self.rotulo = self.create_text(largura / 2, altura / 2, text=texto, fill="white",
                                       font=(FONTE, 12, "bold"))
        self.bind("<Button-1>", self._clicou)

    def _clicou(self, _):
        if self.ativo and self.comando:
            self.comando()

    def configurar(self, texto=None, comando=None, ativo=None):
        if texto is not None:
            self.itemconfig(self.rotulo, text=texto)
        if comando is not None:
            self.comando = comando
        if ativo is not None:
            self.ativo = ativo
            cor = VERMELHO if ativo else VERMELHO_CLARO
            self.itemconfig(self.forma, fill=cor, outline=cor)
            self.config(cursor="hand2" if ativo else "arrow")


# ---------- Funções de teste (usadas quando você não passa as suas) ----------
def _demo_iniciar():
    time.sleep(0.5)


def _demo_parar():
    time.sleep(2)
    return "Texto de exemplo da transcrição da consulta."


class TelaGravacao(tk.Toplevel):
    def __init__(self, master=None, ao_iniciar=None, ao_parar=None, ao_concluir=None,
                 ao_cancelar=None, iniciar_automaticamente=False):
        """
        ao_iniciar : função sem argumentos que manda o back end começar a gravar.
        ao_parar   : função sem argumentos que para, transcreve e RETORNA o resultado.
        ao_concluir: função(resultado) chamada quando a transcrição termina.
        ao_cancelar: (opcional) função que manda o back end parar sem transcrever.
        """
        super().__init__(master)
        self.ao_iniciar = ao_iniciar or _demo_iniciar
        self.ao_parar = ao_parar or _demo_parar
        self.ao_concluir = ao_concluir
        self.ao_cancelar = ao_cancelar

        self.fase = "pronto"   # pronto, iniciando, gravando, transcrevendo, fechando
        self.t0 = 0.0
        self.pisca = False
        self.cancelar_pendente = False

        self.title("AnFast - Nova anamnese")
        self.configure(bg="white")
        self.resizable(False, False)
        self._centralizar(master)
        if master is not None:
            self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self._montar()
        self.after(100, self._focar)
        if iniciar_automaticamente:
            self.after(300, self.iniciar)

    # ----- visual -----
    def _centralizar(self, master):
        if master is not None and master.winfo_viewable():
            x = master.winfo_rootx() + (master.winfo_width() - LARGURA) // 2
            y = master.winfo_rooty() + (master.winfo_height() - ALTURA) // 2
        else:
            x = (self.winfo_screenwidth() - LARGURA) // 2
            y = (self.winfo_screenheight() - ALTURA) // 2
        self.geometry(f"{LARGURA}x{ALTURA}+{max(0, x)}+{max(0, y)}")

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()   # bloqueia a janela de trás enquanto grava
        except tk.TclError:
            pass

    def _montar(self):
        tk.Label(self, text="AnFast", font=(FONTE, 24, "bold"), fg=VERMELHO,
                 bg="white").pack(pady=(32, 8))
        tk.Label(self, text="Nova anamnese", font=(FONTE, 15, "bold"), fg=ESCURO,
                 bg="white").pack()
        tk.Label(self, text="Grave a conversa entre médico e paciente.", font=(FONTE, 10),
                 fg=CINZA, bg="white").pack(pady=(4, 0))

        self.circulo = tk.Canvas(self, width=130, height=130, bg="white", highlightthickness=0)
        self.circulo.pack(pady=(34, 6))
        self.anel = self.circulo.create_oval(15, 15, 115, 115, outline=VERMELHO, width=2,
                                             fill="white")
        self.ponto = self.circulo.create_oval(47, 47, 83, 83, fill=VERMELHO, outline=VERMELHO,
                                              state="hidden")

        self.tempo = tk.Label(self, text="00:00", font=(FONTE, 32, "bold"), fg=ESCURO,
                              bg="white")
        self.tempo.pack()
        self.status = tk.Label(self, text="Pronto para gravar", font=(FONTE, 10), fg=CINZA,
                               bg="white", wraplength=320, justify="center")
        self.status.pack(pady=(2, 18))

        self.botao = _Botao(self, "Iniciar gravação", self.iniciar)
        self.botao.pack()
        self.link_cancelar = tk.Label(self, text="Cancelar", font=(FONTE, 10), fg=CINZA,
                                      bg="white", cursor="hand2")
        self.link_cancelar.pack(pady=14)
        self.link_cancelar.bind("<Button-1>", lambda e: self.cancelar())

    # ----- chamadas ao back end sem travar a janela -----
    def _em_segundo_plano(self, funcao, ao_terminar):
        fila = queue.Queue()

        def tarefa():
            try:
                fila.put((True, funcao()))
            except Exception as erro:
                fila.put((False, erro))

        def checar():
            try:
                ok, resultado = fila.get_nowait()
            except queue.Empty:
                self.after(100, checar)
                return
            ao_terminar(ok, resultado)

        threading.Thread(target=tarefa, daemon=True).start()
        self.after(100, checar)

    # ----- fluxo -----
    def iniciar(self):
        if self.fase != "pronto":
            return
        self.fase = "iniciando"
        self.status.config(text="Iniciando gravação...", fg=CINZA)
        self.botao.configurar(ativo=False)
        self._em_segundo_plano(self.ao_iniciar, self._iniciou)

    def _iniciou(self, ok, resultado):
        if self.cancelar_pendente:   # o usuário cancelou enquanto iniciava
            if ok:
                self._parar_backend_sem_transcrever()
            self._fechar()
            return
        if not ok:
            self.fase = "pronto"
            self.status.config(text=f"Não foi possível iniciar a gravação.\n{resultado}",
                               fg=VERMELHO)
            self.botao.configurar(texto="Tentar novamente", ativo=True)
            return
        self.fase = "gravando"
        self.t0 = time.time()
        self.status.config(text="Gravando...", fg=VERMELHO)
        self.circulo.itemconfig(self.ponto, state="normal")
        self.botao.configurar(texto="Finalizar anamnese", comando=self.parar, ativo=True)
        self._tick()

    def _tick(self):
        if self.fase != "gravando":
            return
        seg = int(time.time() - self.t0)
        h, resto = divmod(seg, 3600)
        m, s = divmod(resto, 60)
        self.tempo.config(text=f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}")
        self.pisca = not self.pisca
        self.circulo.itemconfig(self.anel, fill=ROSA_PISCA if self.pisca else ROSA)
        self.after(250, self._tick)

    def parar(self):
        if self.fase != "gravando":
            return
        self.fase = "transcrevendo"
        self.status.config(text="Transcrevendo com IA... aguarde", fg=CINZA)
        self.circulo.itemconfig(self.anel, fill="white")
        self.circulo.itemconfig(self.ponto, state="hidden")
        self.botao.configurar(ativo=False)
        self.link_cancelar.config(fg=CINZA_CLARO)
        self._em_segundo_plano(self.ao_parar, self._transcreveu)

    def _transcreveu(self, ok, resultado):
        if not ok:
            self.status.config(text=f"Erro ao transcrever.\n{resultado}", fg=VERMELHO)
            self.link_cancelar.config(fg=CINZA)
            self.botao.configurar(texto="Tentar novamente", comando=self._repetir_parar,
                                  ativo=True)
            return
        self._fechar()
        if self.ao_concluir:
            self.ao_concluir(resultado)

    def _repetir_parar(self):
        self.fase = "gravando"   # permite chamar parar() de novo
        self.parar()

    # ----- cancelar / fechar -----
    def cancelar(self):
        if self.fase == "transcrevendo":
            return   # aguarde terminar
        if self.fase == "iniciando":
            self.cancelar_pendente = True
            self.status.config(text="Cancelando...", fg=CINZA)
            return
        if self.fase == "gravando":
            self._parar_backend_sem_transcrever()
        self._fechar()

    def _parar_backend_sem_transcrever(self):
        if self.ao_cancelar:
            threading.Thread(target=self._seguro(self.ao_cancelar), daemon=True).start()

    @staticmethod
    def _seguro(funcao):
        def executar():
            try:
                funcao()
            except Exception:
                pass
        return executar

    def _fechar(self):
        self.fase = "fechando"
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


if __name__ == "__main__":
    raiz = tk.Tk()
    raiz.withdraw()
    tela = TelaGravacao(raiz, ao_concluir=lambda r: print("Resultado:", r))
    raiz.wait_window(tela)
    raiz.destroy()
