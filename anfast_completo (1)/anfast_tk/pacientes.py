"""pacientes.py - dados dos pacientes (salvos automaticamente em pacientes.json).
Para voltar aos dados de exemplo, apague o arquivo pacientes.json.
"""
import copy
import json
import unicodedata
from datetime import date
from pathlib import Path

ARQUIVO = Path(__file__).parent / "pacientes.json"
PARTICULAS = {"de", "da", "do", "dos", "das", "e"}

EXEMPLOS = [
    {
        "nome": "Ana Beatriz Santos", "iniciais": "AB", "data": "26/11/2026",
        "queixa": "Dor abdominal após as refeições",
        "sexo": "Feminino", "idade": 34, "alergias": "Nenhuma conhecida",
        "hda": "Dor em queimação no epigástrio, 30 min após comer. Melhora com jejum.",
        "antecedentes": "Gastrite há 2 anos.",
        "medicamentos": "Omeprazol 20 mg",
        "habitos": "Não fuma. Café 3x ao dia.",
    },
    {
        "nome": "João Pedro Almeida", "iniciais": "JP", "data": "25/11/2026",
        "queixa": "Tosse seca e cansaço",
        "sexo": "Masculino", "idade": 47, "alergias": "Penicilina",
        "hda": "Tosse seca há 10 dias, piora à noite. Cansaço aos médios esforços.",
        "antecedentes": "Asma na infância.",
        "medicamentos": "Nenhum",
        "habitos": "Ex-fumante. Sedentário.",
    },
    {
        "nome": "Maria das Dores Silva", "iniciais": "MD", "data": "24/11/2026",
        "queixa": "Dor de cabeça há 3 dias",
        "sexo": "Feminino", "idade": 58, "alergias": "Dipirona",
        "hda": "Dor pulsátil, mais forte pela manhã, sem febre. Piora com luz forte. Nega trauma.",
        "antecedentes": "Hipertensão e diabetes tipo 2.",
        "medicamentos": "Losartana 50 mg, metformina 850 mg",
        "habitos": "Não fuma. Caminha 2x por semana.",
    },
]


def carregar():
    try:
        with open(ARQUIVO, encoding="utf-8") as f:
            dados = json.load(f)
        if isinstance(dados, list) and dados:
            return dados
    except (OSError, ValueError):
        pass
    return copy.deepcopy(EXEMPLOS)


def salvar():
    try:
        with open(ARQUIVO, "w", encoding="utf-8") as f:
            json.dump(PACIENTES, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


PACIENTES = carregar()   # lista compartilhada: todo o app usa esta mesma lista


def hoje():
    return date.today().strftime("%d/%m/%Y")


def normalizar(texto):
    """Minúsculas, sem acentos e sem espaços repetidos (para comparar nomes)."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def formatar_nome(nome):
    palavras = nome.split()
    return " ".join(w.lower() if i > 0 and w.lower() in PARTICULAS else w.capitalize()
                    for i, w in enumerate(palavras))


def iniciais(nome):
    palavras = [w for w in nome.split() if w.lower() not in PARTICULAS] or nome.split()
    if len(palavras) == 1:
        return palavras[0][:2].upper()
    return (palavras[0][0] + palavras[-1][0]).upper()


def resumir(texto, limite=60):
    primeira = texto.strip().split("\n")[0].split(". ")[0].rstrip(".")
    if len(primeira) > limite:
        primeira = primeira[: limite - 1].rstrip() + "…"
    return primeira or "Anamnese gravada"


def buscar_exato(nome):
    alvo = normalizar(nome)
    for p in PACIENTES:
        if normalizar(p["nome"]) == alvo:
            return p
    return None


def buscar_parecidos(texto):
    """Pacientes cujo nome contém todas as palavras digitadas."""
    palavras = normalizar(texto).split()
    if not palavras:
        return []
    return [p for p in PACIENTES
            if all(w in normalizar(p["nome"]) for w in palavras)]


def adicionar_primeira_consulta(nome, transcricao):
    """Cadastra um paciente novo já com a transcrição da primeira consulta."""
    nome = formatar_nome(nome.strip())
    paciente = {
        "nome": nome,
        "iniciais": iniciais(nome),
        "data": hoje(),
        "queixa": resumir(transcricao),
        "consultas": [{"data": hoje(), "transcricao": transcricao}],
    }
    PACIENTES.insert(0, paciente)
    salvar()
    return paciente


def adicionar_retorno(paciente, transcricao):
    """Soma a nova transcrição aos dados de um paciente que já existe."""
    paciente.setdefault("consultas", []).insert(0, {"data": hoje(), "transcricao": transcricao})
    paciente["data"] = hoje()
    PACIENTES.remove(paciente)
    PACIENTES.insert(0, paciente)   # aparece primeiro na lista
    salvar()
    return paciente
