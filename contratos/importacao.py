"""Importação da EAP (planilha de itens) com prévia, mapeamento de colunas e reconciliação.

Fluxo: ler → mapear colunas (automático, ajustável) → analisar (erros e avisos) → gravar.
Nada é gravado sem confirmação. Diferença para o total comercial exige justificativa.
"""
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook

from contratos.models import BlocoFaturamento, ContratoRevisao, EmpresaFaturadora, ItemContrato
from dominio import calculos as calc

CAMPOS = {
    "codigo": "Código",
    "descricao": "Descrição",
    "unidade": "Unidade",
    "quantidade": "Quantidade",
    "preco_unitario": "Preço unitário",
    "valor": "Valor total",
    "criterio": "Critério de medição",
    "vinculo": "Faturamento (próprio/direto)",
}
OBRIGATORIOS = ("codigo", "descricao", "valor")

SINONIMOS = {
    "codigo": ["código", "codigo", "cód", "cod", "item", "nº", "n°"],
    "descricao": ["descrição", "descricao", "atividades", "atividade", "escopo"],
    "unidade": ["un", "unid", "unidade", "und"],
    "quantidade": ["quantidade", "qtd", "quant", "qtde"],
    "preco_unitario": ["valor unitário", "valor unitario", "preço unitário", "preco unitario", "pu", "unitário"],
    "valor": ["valor total", "total", "valor"],
    "criterio": ["critério", "criterio", "critério de medição"],
    "vinculo": ["vínculo", "vinculo", "faturamento", "faturado por", "tipo"],
}


def _norm(texto):
    return re.sub(r"\s+", " ", str(texto or "").strip().lower().replace("(r$)", "").strip())


def numero(valor) -> Decimal:
    """Aceita número do Excel ou texto brasileiro (1.234,56)."""
    if valor is None or valor == "":
        return Decimal("0")
    if isinstance(valor, (int, float, Decimal)):
        return calc.d(valor)
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if "," in texto or re.fullmatch(r"-?\d{1,3}(\.\d{3})+", texto):
        # padrão brasileiro: vírgula decimal; "55.000" é cinquenta e cinco mil
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return Decimal(texto)
    except InvalidOperation:
        raise ValueError(f"valor inválido: {valor}")


def ler_planilha(arquivo, aba=None):
    """Devolve (cabeçalho, linhas). Procura a linha de cabeçalho nas 15 primeiras."""
    wb = load_workbook(arquivo, data_only=True, read_only=True)
    ws = wb[aba] if aba else wb.worksheets[0]
    todas = [list(r) for r in ws.iter_rows(values_only=True)]
    wb.close()
    melhor, pontos = 0, -1
    for i, linha in enumerate(todas[:15]):
        p = sum(1 for c in linha if any(_norm(c) == s or _norm(c).startswith(s) for lista in SINONIMOS.values() for s in lista))
        if p > pontos:
            melhor, pontos = i, p
    cabecalho = [str(c).strip() if c is not None else "" for c in todas[melhor]] if todas else []
    linhas = [[_json(c) for c in l] for l in todas[melhor + 1:]]
    return cabecalho, linhas


def _json(c):
    if isinstance(c, (int, float)):
        return c
    if isinstance(c, Decimal):
        return str(c)
    return "" if c is None else str(c)


def mapear_auto(cabecalho) -> dict:
    mapa = {}
    usados = set()
    for campo in ("preco_unitario", "valor", "codigo", "descricao", "unidade", "quantidade", "criterio", "vinculo"):
        for idx, titulo in enumerate(cabecalho):
            t = _norm(titulo)
            if idx in usados or not t:
                continue
            if any(t == s or t.startswith(s) for s in SINONIMOS[campo]):
                mapa[campo] = idx
                usados.add(idx)
                break
    return mapa


@dataclass
class Previa:
    itens: list = field(default_factory=list)
    erros: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    total_itens: Decimal = Decimal("0")
    total_comercial: Decimal = Decimal("0")

    @property
    def diferenca(self):
        return calc.dinheiro(self.total_itens - self.total_comercial)

    @property
    def folhas(self):
        return [i for i in self.itens if i["folha"]]


def analisar(linhas, mapa, total_comercial) -> Previa:
    previa = Previa(total_comercial=calc.dinheiro(total_comercial))
    faltando = [CAMPOS[c] for c in OBRIGATORIOS if c not in mapa]
    if faltando:
        previa.erros.append("Mapeie as colunas obrigatórias: " + ", ".join(faltando) + ".")
        return previa

    def cel(linha, campo):
        idx = mapa.get(campo)
        return linha[idx] if idx is not None and idx < len(linha) else ""

    vistos = {}
    for n, linha in enumerate(linhas, start=2):
        codigo = str(cel(linha, "codigo")).strip()
        if codigo.endswith(".0") and codigo.replace(".", "").isdigit():
            codigo = codigo[:-2]
        descricao = str(cel(linha, "descricao")).strip()
        if not codigo and not descricao:
            continue
        if not codigo:
            previa.avisos.append(f"Linha {n}: sem código, ignorada ({descricao[:40]}).")
            continue
        if codigo in vistos:
            previa.erros.append(f"Linha {n}: código {codigo} repetido (já na linha {vistos[codigo]}).")
            continue
        try:
            qtd, pu, valor = (numero(cel(linha, c)) for c in ("quantidade", "preco_unitario", "valor"))
        except ValueError as e:
            previa.erros.append(f"Linha {n}: {e}.")
            continue
        vistos[codigo] = n
        previa.itens.append({"linha": n, "codigo": codigo, "descricao": descricao[:300],
                             "unidade": str(cel(linha, "unidade")).strip()[:12],
                             "quantidade": str(calc.quantidade(qtd)), "preco_unitario": str(calc.dinheiro(pu)),
                             "valor": str(calc.dinheiro(valor)), "criterio_txt": str(cel(linha, "criterio")),
                             "vinculo_txt": str(cel(linha, "vinculo"))})

    codigos = {i["codigo"] for i in previa.itens}
    for i in previa.itens:
        pai = i["codigo"].rsplit(".", 1)[0] if "." in i["codigo"] else None
        if pai and pai not in codigos:
            previa.erros.append(f"Linha {i['linha']}: item {i['codigo']} sem o pacote {pai} na planilha.")
            pai = None
        i["pai"] = pai
        i["nivel"] = i["codigo"].count(".") + 1
    pais = {i["pai"] for i in previa.itens if i["pai"]}
    por_codigo = {i["codigo"]: i for i in previa.itens}
    for i in previa.itens:
        i["folha"] = i["codigo"] not in pais
        i["vinculo"] = _vinculo(i, por_codigo)
        i["criterio"] = _criterio(i)
        if i["folha"]:
            q, pu, v = Decimal(i["quantidade"]), Decimal(i["preco_unitario"]), Decimal(i["valor"])
            if q and pu and abs(calc.dinheiro(q * pu) - v) > Decimal("0.01"):
                previa.avisos.append(f"Item {i['codigo']}: quantidade × preço ({calc.dinheiro(q * pu)}) "
                                     f"difere do valor ({v}). Vale o valor.")
            if v <= 0:
                previa.avisos.append(f"Item {i['codigo']}: valor zerado, não poderá ser medido.")
    previa.total_itens = calc.dinheiro(sum((Decimal(i["valor"]) for i in previa.folhas), Decimal("0")))
    for codigo in sorted(pais):
        filhos = sum((Decimal(i["valor"]) for i in previa.itens if i["pai"] == codigo), Decimal("0"))
        declarado = Decimal(por_codigo[codigo]["valor"])
        if declarado and abs(filhos - declarado) > Decimal("0.01"):
            previa.avisos.append(f"Pacote {codigo}: soma dos subitens ({calc.dinheiro(filhos)}) difere do total "
                                 f"informado ({declarado}). Vale a soma dos subitens.")
    if not previa.folhas:
        previa.erros.append("Nenhum item encontrado. Confira o mapeamento das colunas.")
    return previa


def _vinculo(item, por_codigo):
    texto = _norm(item["vinculo_txt"]) + " " + _norm(item["descricao"])
    if "direto" in texto:
        return ItemContrato.Vinculo.DIRETO
    if "misto" in _norm(item["vinculo_txt"]):
        return ItemContrato.Vinculo.MISTO
    pai = por_codigo.get(item.get("pai") or "")
    return _vinculo(pai, por_codigo) if pai else ItemContrato.Vinculo.PROPRIO


def _criterio(item):
    texto = _norm(item["criterio_txt"])
    if texto.startswith("quant"):
        return ItemContrato.Criterio.QUANTIDADE
    if texto.startswith("perc") or texto == "%" or texto.startswith("marco"):
        return ItemContrato.Criterio.PERCENTUAL
    un = _norm(item["unidade"])
    if un and un not in ("vb", "verba", "%", "gl", "global", "cj") and Decimal(item["quantidade"]) > 0 \
            and Decimal(item["preco_unitario"]) > 0 and Decimal(item["quantidade"]) != 1:
        return ItemContrato.Criterio.QUANTIDADE
    return ItemContrato.Criterio.PERCENTUAL


@transaction.atomic
def gravar(contrato, previa: Previa, justificativa: str):
    if previa.erros:
        raise calc.RegraViolada("Corrija os erros da prévia antes de importar.")
    if contrato.bms.exists():
        raise calc.RegraViolada("O contrato já tem BMs. Mudança de itens agora só por aditivo.")
    if previa.diferenca and not justificativa.strip():
        raise calc.RegraViolada("A soma dos itens difere do total comercial: registre a justificativa.")
    bloco_anterior = dict(contrato.itens_vigentes().exclude(bloco=None).values_list("codigo", "bloco_id"))
    principal, direto = blocos_padrao(contrato, precisa_direto=any(i["vinculo"] == "direto" for i in previa.itens))
    numero_rev = (contrato.revisoes.order_by("-numero").values_list("numero", flat=True).first() or 0) + 1
    contrato.revisoes.filter(aprovada=True).update(aprovada=False)
    revisao = ContratoRevisao.objects.create(
        contrato=contrato, numero=numero_rev, origem=ContratoRevisao.Origem.BASELINE,
        descricao="Importação da planilha de itens", valor_total=previa.total_itens,
        diferenca_comercial=previa.diferenca, justificativa_diferenca=justificativa.strip(),
        aprovada=True, aprovada_em=timezone.now())
    criados = {}
    for ordem, i in enumerate(previa.itens):
        valor = Decimal(i["valor"])
        if not i["folha"]:
            valor = sum((Decimal(f["valor"]) for f in previa.folhas if f["codigo"].startswith(i["codigo"] + ".")),
                        Decimal("0"))
        pai = criados.get(i["pai"])
        bloco_id = (bloco_anterior.get(i["codigo"]) or (pai.bloco_id if pai else None)
                    or (direto.pk if i["vinculo"] == "direto" and direto else principal.pk))
        criados[i["codigo"]] = ItemContrato.objects.create(
            contrato=contrato, revisao=revisao, pai=pai, nivel=i["nivel"], ordem=ordem,
            codigo=i["codigo"], descricao=i["descricao"], unidade=i["unidade"],
            quantidade=Decimal(i["quantidade"]), preco_unitario=Decimal(i["preco_unitario"]),
            valor=calc.dinheiro(valor), criterio=i["criterio"], vinculo_financeiro=i["vinculo"], bloco_id=bloco_id)
    return revisao


def blocos_padrao(contrato, precisa_direto=False):
    """Garante o bloco próprio principal (e o de faturamento direto, se houver itens diretos)."""
    blocos = list(contrato.blocos.order_by("ordem", "id"))
    principal = next((b for b in blocos if b.tipo == BlocoFaturamento.Tipo.PROPRIO), None)
    if principal is None:
        empresa = (EmpresaFaturadora.objects.filter(organizacao=contrato.organizacao, ativa=True).first()
                   or EmpresaFaturadora.objects.create(organizacao=contrato.organizacao,
                                                       nome=contrato.organizacao.nome))
        principal = BlocoFaturamento.objects.create(contrato=contrato, ordem=1, nome=empresa.nome, empresa=empresa)
    direto = next((b for b in blocos if b.tipo == BlocoFaturamento.Tipo.DIRETO), None)
    if direto is None and precisa_direto:
        direto = BlocoFaturamento.objects.create(contrato=contrato, ordem=len(blocos) + 2, nome="Faturamento direto",
                                                 tipo=BlocoFaturamento.Tipo.DIRETO)
    return principal, direto

