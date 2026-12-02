"""tela_salvar.py - janela mostrada depois da gravação.
Pergunta se é a primeira consulta, pede o nome do paciente e salva:
  - primeira consulta -> cadastra o paciente novo na lista
  - retorno           -> soma a transcrição aos dados do paciente que já existe
"""
import tkinter as tk
from tkinter import messagebox

import pacientes
from tela_gravacao import _Botao, VERMELHO, ESCURO, CINZA, FONTE

LINHA = "#E4DCDC"
LARGURA, ALTURA = 380, 590


class TelaSalvarAnamnese(tk.Toplevel):
    def __init__(self, master, transcricao, ao_salvar=None):
        """ao_salvar: função(paciente) chamada depois de salvar."""
        super().__init__(master)
        self.ao_salvar = ao_salvar
        self.title("AnFast - Salvar anamnese")
        self.configure(bg="white")
        self.resizable(False, False)
        x = master.winfo_rootx() + (master.winfo_width() - LARGURA) // 2
        y = master.winfo_rooty() + (master.winfo_height() - ALTURA) // 2
        self.geometry(f"{LARGURA}x{ALTURA}+{max(0, x)}+{max(0, y)}")
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.cancelar)

        self.opcao = tk.StringVar(value="")
        self._montar(transcricao)
        self.after(100, self._focar)

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except tk.TclError:
            pass

    def _montar(self, transcricao):
        tk.Label(self, text="Salvar anamnese", font=(FONTE, 16, "bold"), fg=VERMELHO,
                 bg="white").pack(anchor="w", padx=24, pady=(20, 6))
        tk.Label(self, text="Transcrição (você pode editar)", font=(FONTE, 9), fg=CINZA,
                 bg="white").pack(anchor="w", padx=24)
        self.caixa = tk.Text(self, height=7, wrap="word", font=(FONTE, 10), fg=ESCURO,
                             relief="flat", highlightthickness=1, highlightbackground=LINHA,
                             padx=8, pady=8)
        self.caixa.pack(fill="x", padx=24, pady=(4, 14))
        self.caixa.insert("1.0", transcricao)

        tk.Label(self, text="É a primeira consulta deste paciente?", font=(FONTE, 11, "bold"),
                 fg=ESCURO, bg="white").pack(anchor="w", padx=24)
        for texto, valor in (("Sim, é a primeira consulta", "primeira"),
                             ("Não, já é paciente (retorno)", "retorno")):
            tk.Radiobutton(self, text=texto, value=valor, variable=self.opcao,
                           command=self._atualizar_dica, font=(FONTE, 10), fg=ESCURO,
                           bg="white", activebackground="white", anchor="w",
                           cursor="hand2").pack(anchor="w", padx=20)

        tk.Label(self, text="Nome do paciente", font=(FONTE, 11, "bold"), fg=ESCURO,
                 bg="white").pack(anchor="w", padx=24, pady=(14, 4))
        borda = tk.Frame(self, bg="white", highlightthickness=1, highlightbackground=LINHA,
                         highlightcolor=VERMELHO)
        borda.pack(fill="x", padx=24)
        self.entrada = tk.Entry(borda, font=(FONTE, 11), bd=0, relief="flat", fg=ESCURO,
                                insertbackground=VERMELHO)
        self.entrada.pack(fill="x", padx=10, pady=9)
        self.entrada.bind("<KeyRelease>", lambda e: self._atualizar_dica())

        self.dica = tk.Label(self, text="", font=(FONTE, 9), fg=CINZA, bg="white",
                             wraplength=330, justify="left")
        self.dica.pack(anchor="w", padx=24, pady=(6, 0))
        self.erro = tk.Label(self, text="", font=(FONTE, 9, "bold"), fg=VERMELHO, bg="white",
                             wraplength=330, justify="left")
        self.erro.pack(anchor="w", padx=24, pady=(2, 8))

        _Botao(self, "Salvar anamnese", self.salvar, largura=332).pack()
        cancelar = tk.Label(self, text="Cancelar", font=(FONTE, 10), fg=CINZA, bg="white",
                            cursor="hand2")
        cancelar.pack(pady=10)
        cancelar.bind("<Button-1>", lambda e: self.cancelar())

    # ----- dica ao digitar -----
    def _atualizar_dica(self):
        self.erro.config(text="")
        nome = self.entrada.get().strip()
        opcao = self.opcao.get()
        texto, cor = "", CINZA
        if nome and opcao == "retorno":
            achados = pacientes.buscar_parecidos(nome)
            if not achados:
                texto, cor = "Nenhum paciente encontrado com esse nome.", VERMELHO
            elif len(achados) == 1:
                texto = f'Paciente encontrado: {achados[0]["nome"]}'
            else:
                nomes = ", ".join(p["nome"] for p in achados[:3])
                texto = f"Mais de um paciente encontrado ({nomes}). Digite o nome completo."
        elif nome and opcao == "primeira" and pacientes.buscar_exato(nome):
            texto = ("Já existe um paciente com esse nome. "
                     "Se ele já foi atendido, marque \"Não, já é paciente\".")
            cor = VERMELHO
        self.dica.config(text=texto, fg=cor)

    # ----- salvar / cancelar -----
    def _mostrar_erro(self, mensagem):
        self.erro.config(text=mensagem)

    def salvar(self):
        texto = self.caixa.get("1.0", "end").strip()
        nome = self.entrada.get().strip()
        opcao = self.opcao.get()
        if not texto:
            return self._mostrar_erro("A transcrição está vazia.")
        if not opcao:
            return self._mostrar_erro("Informe se é a primeira consulta.")
        if not nome:
            return self._mostrar_erro("Digite o nome do paciente.")

        if opcao == "primeira":
            if pacientes.buscar_exato(nome):
                return self._mostrar_erro("Já existe um paciente com esse nome.")
            paciente = pacientes.adicionar_primeira_consulta(nome, texto)
        else:
            achados = pacientes.buscar_parecidos(nome)
            alvo = pacientes.buscar_exato(nome) or (achados[0] if len(achados) == 1 else None)
            if alvo is None:
                return self._mostrar_erro(
                    "Paciente não encontrado." if not achados
                    else "Mais de um paciente com esse nome. Digite o nome completo.")
            paciente = pacientes.adicionar_retorno(alvo, texto)

        self.grab_release()
        self.destroy()
        if self.ao_salvar:
            self.ao_salvar(paciente)

    def cancelar(self):
        if messagebox.askyesno("AnFast", "Descartar a transcrição sem salvar?", parent=self):
            self.grab_release()
            self.destroy()
