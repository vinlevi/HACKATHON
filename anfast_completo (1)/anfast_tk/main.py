"""AnFast - front end em Tkinter (já vem com o Python, não precisa instalar nada).
Telas: Início, Pacientes e Detalhe da anamnese.
Rodar:  python main.py
"""
import tkinter as tk
from pathlib import Path

import api
from pacientes import PACIENTES
from tela_gravacao import TelaGravacao
from tela_salvar import TelaSalvarAnamnese

ASSETS = Path(__file__).parent / "assets"

# ---------- Identidade visual ----------
VERMELHO = "#C8282E"
ROSA = "#FBE9E9"
ESCURO = "#222222"
CINZA = "#6B6B6B"
LINHA = "#E4DCDC"
FUNDO = "#F5F1F0"
FONTE = "Segoe UI"
LARGURA, ALTURA = 400, 680

PLACEHOLDER = "Buscar paciente pelo nome"


# ---------- Utilitários de desenho ----------
def retangulo_arredondado(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


_contador = [0]


def desenhar_botao(c, x1, y1, x2, y2, texto, preenchido, comando):
    """Desenha um botão arredondado em qualquer Canvas."""
    _contador[0] += 1
    tag = f"btn{_contador[0]}"
    if preenchido:
        retangulo_arredondado(c, x1, y1, x2, y2, 12, fill=VERMELHO, outline=VERMELHO, width=2, tags=tag)
        cor_texto = "white"
    else:
        retangulo_arredondado(c, x1, y1, x2, y2, 12, fill="#FFF5F5", outline=VERMELHO, width=2, tags=tag)
        cor_texto = VERMELHO
    c.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=texto, fill=cor_texto,
                  font=(FONTE, 12, "bold"), tags=tag)
    c.tag_bind(tag, "<Button-1>", lambda e: comando())
    c.tag_bind(tag, "<Enter>", lambda e: c.config(cursor="hand2"))
    c.tag_bind(tag, "<Leave>", lambda e: c.config(cursor=""))


def botao(pai, texto, comando, preenchido=True, largura=344, altura=50):
    c = tk.Canvas(pai, width=largura, height=altura, bg="white", highlightthickness=0)
    desenhar_botao(c, 2, 2, largura - 2, altura - 2, texto, preenchido, comando)
    return c


def avatar(pai, iniciais, tam=40, fundo="white"):
    c = tk.Canvas(pai, width=tam, height=tam, bg=fundo, highlightthickness=0)
    c.create_oval(1, 1, tam - 1, tam - 1, fill=ROSA, outline=ROSA)
    c.create_text(tam / 2, tam / 2, text=iniciais, fill=VERMELHO,
                  font=(FONTE, int(tam * 0.3), "bold"))
    return c


def clicavel(widget, comando):
    """Torna um widget (e todos os filhos) clicável."""
    widget.bind("<Button-1>", lambda e: comando())
    try:
        widget.configure(cursor="hand2")
    except tk.TclError:
        pass
    for filho in widget.winfo_children():
        clicavel(filho, comando)


class AreaRolavel(tk.Frame):
    """Área com barra de rolagem. Coloque os widgets dentro de .interno"""

    def __init__(self, pai, bg="white"):
        super().__init__(pai, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.barra = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.interno = tk.Frame(self.canvas, bg=bg)
        self.janela = self.canvas.create_window((0, 0), window=self.interno, anchor="nw")
        self.canvas.configure(yscrollcommand=self.barra.set)
        self.barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.interno.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self.janela, width=e.width))
        self.bind_all("<MouseWheel>", self._roda)
        self.bind("<Destroy>", lambda e: self.unbind_all("<MouseWheel>")
                  if e.widget is self else None)

    def _roda(self, evento):
        try:
            if evento.widget.winfo_toplevel() is not self.winfo_toplevel():
                return
            if self.interno.winfo_height() > self.canvas.winfo_height():
                self.canvas.yview_scroll(-1 if evento.delta > 0 else 1, "units")
        except tk.TclError:
            pass


# ---------- Aplicativo ----------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AnFast")
        self.configure(bg=FUNDO)
        self.resizable(False, False)
        x = (self.winfo_screenwidth() - LARGURA) // 2
        y = max(0, (self.winfo_screenheight() - ALTURA) // 2 - 30)
        self.geometry(f"{LARGURA}x{ALTURA}+{x}+{y}")

        self.img_home = tk.PhotoImage(file=str(ASSETS / "logo_home.png"))
        self.img_heart = tk.PhotoImage(file=str(ASSETS / "logo_heart.png"))

        self.busca = ""
        self.container = tk.Frame(self, bg="white", width=LARGURA, height=ALTURA)
        self.container.pack(fill="both", expand=True)
        self.container.pack_propagate(False)
        self.ir("inicio")

    # ----- navegação -----
    def ir(self, tela, paciente=None):
        for w in self.container.winfo_children():
            w.destroy()
        if tela != "pacientes":
            self.busca = ""
        if tela == "inicio":
            self.tela_inicio()
        elif tela == "pacientes":
            self.tela_pacientes()
        else:
            self.tela_detalhe(paciente)

    def comecar_anamnese(self):
        """Abre a janela de gravação (Iniciar gravação -> Finalizar anamnese)."""
        TelaGravacao(
            self,
            ao_iniciar=api.iniciar_gravacao,        # back end começa a gravar
            ao_parar=api.parar_e_transcrever,       # back end para e transcreve
            ao_concluir=self.receber_transcricao,   # recebe o resultado
        )

    def receber_transcricao(self, resultado):
        """Depois da gravação: pergunta se é a 1ª consulta, pede o nome e salva."""
        TelaSalvarAnamnese(self, str(resultado),
                           ao_salvar=lambda paciente: self.ir("detalhe", paciente))

    # ----- cabeçalho -----
    def cabecalho(self, ativo):
        f = tk.Frame(self.container, bg="white")
        f.pack(fill="x", padx=20, pady=(16, 8))
        esq = tk.Frame(f, bg="white")
        esq.pack(side="left")
        tk.Label(esq, image=self.img_heart, bg="white", bd=0).pack(side="left")
        tk.Label(esq, text="An", font=(FONTE, 16, "bold"), fg=ESCURO, bg="white",
                 bd=0, padx=0).pack(side="left", padx=(6, 0))
        tk.Label(esq, text="Fast", font=(FONTE, 16, "bold"), fg=VERMELHO, bg="white",
                 bd=0, padx=0).pack(side="left")

        dir_ = tk.Frame(f, bg="white")
        dir_.pack(side="right")
        for texto, destino, esta_ativo in (("Início", "inicio", ativo == "inicio"),
                                           ("Pacientes", "pacientes", ativo == "pacientes")):
            lbl = tk.Label(dir_, text=texto, font=(FONTE, 9, "bold"),
                           fg=VERMELHO if esta_ativo else CINZA,
                           bg=ROSA if esta_ativo else "white", padx=10, pady=4)
            lbl.pack(side="left", padx=2)
            clicavel(lbl, lambda d=destino: self.ir(d))

    # ----- tela 1: início -----
    def tela_inicio(self):
        c = tk.Canvas(self.container, width=LARGURA, height=ALTURA, highlightthickness=0, bg="white")
        c.pack(fill="both", expand=True)
        # degradê branco -> rosa
        for y in range(ALTURA):
            t = max(0.0, (y / ALTURA - 0.45) / 0.55)
            r = int(255 + (232 - 255) * t)
            g = int(255 + (160 - 255) * t)
            b = int(255 + (164 - 255) * t)
            c.create_line(0, y, LARGURA, y, fill=f"#{r:02x}{g:02x}{b:02x}")

        c.create_image(28, 230, image=self.img_home, anchor="nw")
        c.create_text(28, 350, anchor="nw", width=344, fill=ESCURO,
                      text="Agilizando consultas e economizando tempo", font=(FONTE, 13, "bold"))
        c.create_text(28, 405, anchor="nw", width=344, fill=CINZA,
                      text="Registre a anamnese em poucos campos e consulte depois, em um só lugar.",
                      font=(FONTE, 10))
        desenhar_botao(c, 28, 490, 372, 540, "Começar anamnese", True, self.comecar_anamnese)
        desenhar_botao(c, 28, 552, 372, 602, f"Ver pacientes ({len(PACIENTES)})", False,
                       lambda: self.ir("pacientes"))

    # ----- tela 2: pacientes -----
    def tela_pacientes(self):
        self.cabecalho("pacientes")
        # botão fixo no rodapé (empacotado antes para nunca ser espremido)
        rodape = botao(self.container, "Começar anamnese", self.comecar_anamnese, largura=360)
        rodape.pack(side="bottom", pady=(0, 20))
        corpo = tk.Frame(self.container, bg="white")
        corpo.pack(fill="both", expand=True, padx=20)

        tk.Label(corpo, text="Pacientes", font=(FONTE, 20, "bold"), fg=ESCURO,
                 bg="white").pack(anchor="w", pady=(8, 0))
        tk.Label(corpo, text="Anamneses já gravadas.", font=(FONTE, 10), fg=CINZA,
                 bg="white").pack(anchor="w", pady=(0, 8))

        # campo de busca com texto de exemplo
        caixa = tk.Frame(corpo, bg="white", highlightthickness=1, highlightbackground=LINHA,
                         highlightcolor=VERMELHO)
        caixa.pack(fill="x", pady=(0, 8))
        entrada = tk.Entry(caixa, font=(FONTE, 11), bd=0, relief="flat", fg=CINZA,
                           insertbackground=VERMELHO)
        entrada.pack(fill="x", padx=10, pady=10)
        entrada.insert(0, self.busca if self.busca else PLACEHOLDER)
        if self.busca:
            entrada.config(fg=ESCURO)

        area = AreaRolavel(corpo)
        area.pack(fill="both", expand=True)
        lista = area.interno

        def atualizar(_=None):
            texto = entrada.get()
            self.busca = "" if texto == PLACEHOLDER else texto
            for w in lista.winfo_children():
                w.destroy()
            termo = self.busca.strip().lower()
            achados = [p for p in PACIENTES if termo in p["nome"].lower()]
            if not achados:
                tk.Label(lista, text="Nenhum paciente encontrado. Confira o nome digitado.",
                         font=(FONTE, 10), fg=CINZA, bg="white", wraplength=340,
                         justify="left").pack(anchor="w", pady=8)
            for p in achados:
                self.item_paciente(lista, p)

        def ao_focar(_):
            if entrada.get() == PLACEHOLDER:
                entrada.delete(0, "end")
                entrada.config(fg=ESCURO)

        def ao_sair(_):
            if not entrada.get():
                entrada.insert(0, PLACEHOLDER)
                entrada.config(fg=CINZA)

        entrada.bind("<FocusIn>", ao_focar)
        entrada.bind("<FocusOut>", ao_sair)
        entrada.bind("<KeyRelease>", atualizar)
        atualizar()

    def item_paciente(self, pai, p):
        linha = tk.Frame(pai, bg="white")
        linha.pack(fill="x")
        conteudo = tk.Frame(linha, bg="white")
        conteudo.pack(fill="x", pady=12)

        avatar(conteudo, p["iniciais"]).pack(side="left", anchor="n")
        tk.Label(conteudo, text=p["data"], font=(FONTE, 8), fg=CINZA,
                 bg="white").pack(side="right", anchor="n")
        meio = tk.Frame(conteudo, bg="white")
        meio.pack(side="left", padx=12, anchor="n")
        tk.Label(meio, text=p["nome"], font=(FONTE, 11, "bold"), fg=ESCURO, bg="white",
                 wraplength=190, justify="left").pack(anchor="w")
        tk.Label(meio, text=p["queixa"], font=(FONTE, 9), fg=CINZA, bg="white",
                 wraplength=190, justify="left").pack(anchor="w")

        tk.Frame(linha, bg=LINHA, height=1).pack(fill="x")
        clicavel(conteudo, lambda p=p: self.ir("detalhe", p))

    # ----- tela 3: detalhe -----
    def tela_detalhe(self, p):
        self.cabecalho("pacientes")
        area = AreaRolavel(self.container)
        area.pack(fill="both", expand=True, padx=(20, 6))
        corpo = area.interno

        voltar = tk.Label(corpo, text="Voltar aos pacientes", font=(FONTE, 9, "bold"),
                          fg=VERMELHO, bg="white")
        voltar.pack(anchor="w", pady=(2, 8))
        clicavel(voltar, lambda: self.ir("pacientes"))

        topo = tk.Frame(corpo, bg="white")
        topo.pack(fill="x", pady=(0, 10))
        avatar(topo, p["iniciais"], 56).pack(side="left", anchor="n")
        info = tk.Frame(topo, bg="white")
        info.pack(side="left", padx=14, anchor="n")
        partes = [p["sexo"]] if p.get("sexo") else []
        if p.get("idade"):
            partes.append(f'{p["idade"]} anos')
        perfil = ", ".join(partes)
        subtitulo = (perfil + ". " if perfil else "") + f'Anamnese de {p["data"]}'
        tk.Label(info, text=p["nome"], font=(FONTE, 15, "bold"), fg=ESCURO, bg="white",
                 wraplength=250, justify="left").pack(anchor="w")
        tk.Label(info, text=subtitulo, font=(FONTE, 9), fg=CINZA, bg="white",
                 wraplength=250, justify="left").pack(anchor="w")

        if p.get("alergias"):
            alerta = tk.Frame(corpo, bg=ROSA)
            alerta.pack(fill="x", pady=(0, 6))
            tk.Frame(alerta, bg=VERMELHO, width=4).pack(side="left", fill="y")
            tk.Label(alerta, text="Alergias:", font=(FONTE, 10, "bold"), fg=VERMELHO,
                     bg=ROSA).pack(side="left", padx=(10, 4), pady=10)
            tk.Label(alerta, text=p["alergias"], font=(FONTE, 10), fg=ESCURO,
                     bg=ROSA).pack(side="left", pady=10)

        secoes = [("Queixa principal", p.get("queixa")),
                  ("História da doença atual", p.get("hda")),
                  ("Antecedentes", p.get("antecedentes")),
                  ("Medicamentos em uso", p.get("medicamentos")),
                  ("Hábitos de vida", p.get("habitos"))]
        for titulo, texto in secoes:
            if not texto:
                continue
            tk.Frame(corpo, bg=LINHA, height=1).pack(fill="x", pady=(8, 6))
            tk.Label(corpo, text=titulo, font=(FONTE, 10, "bold"), fg=VERMELHO,
                     bg="white").pack(anchor="w")
            tk.Label(corpo, text=texto, font=(FONTE, 10), fg=ESCURO, bg="white",
                     wraplength=320, justify="left").pack(anchor="w")

        consultas = p.get("consultas", [])
        if consultas:
            tk.Frame(corpo, bg=LINHA, height=1).pack(fill="x", pady=(14, 8))
            tk.Label(corpo, text="Consultas gravadas", font=(FONTE, 12, "bold"), fg=ESCURO,
                     bg="white").pack(anchor="w")
            for c in consultas:
                caixa = tk.Frame(corpo, bg=ROSA)
                caixa.pack(fill="x", pady=(8, 0))
                tk.Label(caixa, text=f'Consulta de {c["data"]}', font=(FONTE, 10, "bold"),
                         fg=VERMELHO, bg=ROSA).pack(anchor="w", padx=10, pady=(8, 2))
                tk.Label(caixa, text=c["transcricao"], font=(FONTE, 10), fg=ESCURO, bg=ROSA,
                         wraplength=300, justify="left").pack(anchor="w", padx=10, pady=(0, 10))
        tk.Frame(corpo, bg="white", height=20).pack()


if __name__ == "__main__":
    App().mainloop()
