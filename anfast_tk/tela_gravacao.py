import tkinter as tk
from tkinter import messagebox
import time


# Identidade visual do AnFast
VERMELHO = "#C8282E"
ESCURO = "#222222"
CINZA = "#6B6B6B"
ROSA = "#FBE9E9"
FONTE = "Segoe UI"


class TelaGravacao(tk.Toplevel):

    def __init__(
        self,
        pai,
        iniciar_gravacao,
        finalizar_gravacao,
        cancelar_gravacao
    ):

        super().__init__(pai)

        # Configurações da janela
        self.title("AnFast - Nova anamnese")
        self.geometry("400x500")
        self.configure(bg="white")
        self.resizable(False, False)

        # Funções de gravação do sistema existente
        self.funcao_iniciar = iniciar_gravacao
        self.funcao_finalizar = finalizar_gravacao
        self.funcao_cancelar = cancelar_gravacao

        # Variáveis de controle do cronômetro
        self.gravando = False
        self.inicio = None
        self.timer_id = None

        # Mantém a janela acima do aplicativo principal
        self.transient(pai)
        self.grab_set()

        self.protocol(
            "WM_DELETE_WINDOW",
            self.cancelar
        )

        self.criar_elementos()

    # ---------- INTERFACE VISUAL ----------

    def criar_elementos(self):

        tk.Label(
            self,
            text="AnFast",
            font=(FONTE, 26, "bold"),
            fg=VERMELHO,
            bg="white"
        ).pack(pady=(25, 10))

        tk.Label(
            self,
            text="Nova anamnese",
            font=(FONTE, 18, "bold"),
            fg=ESCURO,
            bg="white"
        ).pack()

        tk.Label(
            self,
            text="Grave a conversa entre médico e paciente.",
            font=(FONTE, 10),
            fg=CINZA,
            bg="white",
            wraplength=330
        ).pack(pady=10)

        # Indicador circular de gravação
        self.indicador = tk.Canvas(
            self,
            width=100,
            height=100,
            bg="white",
            highlightthickness=0
        )

        self.indicador.pack(pady=10)

        self.circulo = self.indicador.create_oval(
            10, 10, 90, 90,
            fill=ROSA,
            outline=VERMELHO,
            width=2
        )

        # Cronômetro da gravação
        self.tempo = tk.Label(
            self,
            text="00:00",
            font=(FONTE, 32, "bold"),
            fg=ESCURO,
            bg="white"
        )

        self.tempo.pack()

        # Exibe o estado atual da gravação
        self.status = tk.Label(
            self,
            text="Pronto para gravar",
            font=(FONTE, 11),
            fg=CINZA,
            bg="white"
        )

        self.status.pack(pady=8)

        # Botão principal
        self.botao_gravar = tk.Button(
            self,
            text="Iniciar gravação",
            command=self.alternar_gravacao,
            bg=VERMELHO,
            fg="white",
            font=(FONTE, 12, "bold"),
            relief="flat",
            cursor="hand2",
            width=26,
            height=2
        )

        self.botao_gravar.pack(pady=10)

        # Botão de cancelamento
        tk.Button(
            self,
            text="Cancelar",
            command=self.cancelar,
            bg="white",
            fg=VERMELHO,
            font=(FONTE, 11),
            relief="flat",
            cursor="hand2"
        ).pack()

    # ---------- CONTROLE DA GRAVAÇÃO ----------

    def alternar_gravacao(self):

        if self.gravando:
            self.finalizar()
        else:
            self.iniciar()

    # Inicia a gravação e o cronômetro
    def iniciar(self):

        try:

            self.funcao_iniciar()

            self.gravando = True
            self.inicio = time.monotonic()

            self.status.config(
                text="Gravando consulta...",
                fg=VERMELHO
            )

            self.indicador.itemconfig(
                self.circulo,
                fill=VERMELHO
            )

            self.botao_gravar.config(
                text="Finalizar gravação"
            )

            self.atualizar_tempo()

        except Exception as erro:

            messagebox.showerror(
                "Erro na gravação",
                str(erro),
                parent=self
            )

    # Atualiza o cronômetro sem travar a interface
    def atualizar_tempo(self):

        if not self.gravando:
            return

        segundos = int(
            time.monotonic() - self.inicio
        )

        minutos, segundos = divmod(segundos, 60)

        self.tempo.config(
            text=f"{minutos:02d}:{segundos:02d}"
        )

        self.timer_id = self.after(
            200,
            self.atualizar_tempo
        )

    # Interrompe a atualização do cronômetro
    def parar_cronometro(self):

        if self.timer_id is not None:

            self.after_cancel(self.timer_id)
            self.timer_id = None

    # Finaliza a gravação
    def finalizar(self):

        self.gravando = False
        self.parar_cronometro()

        self.botao_gravar.config(
            state="disabled"
        )

        try:

            # Executa a função do sistema existente
            self.funcao_finalizar()

        except Exception as erro:

            messagebox.showerror(
                "Erro ao finalizar",
                str(erro),
                parent=self
            )

        finally:

            self.destroy()

    # Cancela a gravação
    def cancelar(self):

        if self.gravando:

            confirmar = messagebox.askyesno(
                "Cancelar gravação",
                "Deseja cancelar a gravação atual?",
                parent=self
            )

            if not confirmar:
                return

            try:

                self.funcao_cancelar()

            except Exception as erro:

                messagebox.showerror(
                    "Erro ao cancelar",
                    str(erro),
                    parent=self
                )

                return

        self.gravando = False
        self.parar_cronometro()
        self.destroy()