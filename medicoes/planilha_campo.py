"""Planilha de campo: a obra ou o PCP preenche onde cada item está (acumulado) e envia de volta.

Só as células amarelas ficam liberadas para digitar; o resto fica protegido para não quebrar.
"""
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.worksheet.datavalidation import DataValidation

from medicoes import servicos

ABA = "Preencher"
CAB = 6  # linha do cabeçalho
ESCURO, AMARELO, CINZA = "333333", "FFF2B3", "F2F2F2"
fino = Side(style="thin", color="D0D0D0")


def _f(**kw):
    base = dict(name="Arial", size=10)
    base.update(kw)
    return Font(**base)


def gerar(bm) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = ABA
    ws.sheet_view.showGridLines = False
    c = bm.contrato
    ws["A1"] = f"Planilha de campo · {c.codigo} · BM{bm.numero:02d} · competência {bm.competencia:%m/%Y}"
    ws["A1"].font = _f(bold=True, size=13)
    ws["A2"] = c.titulo
    ws["A3"] = ("Preencha só as colunas amarelas: ONDE O ITEM ESTÁ AGORA (acumulado, não o avanço do mês) "
                "e a observação. Itens em % vão de 0 a 100. Depois envie o arquivo no app, na tela do BM.")
    ws["A3"].font = _f(italic=True, color="A34D17")
    ws.merge_cells("A3:I3")
    ws["A3"].alignment = Alignment(wrap_text=True)
    ws.row_dimensions[3].height = 30

    titulos = ["ID", "Código", "Descrição", "Un", "Contratado", "Já medido (BMs aprovados)", "Saldo",
               "ACUMULADO ATUAL", "Observação do avanço físico"]
    larg = [6, 9, 48, 6, 12, 14, 11, 16, 44]
    for j, (t, w) in enumerate(zip(titulos, larg), start=1):
        x = ws.cell(CAB, j, t)
        x.font = _f(bold=True, color="FFFFFF")
        x.fill = PatternFill("solid", start_color=ESCURO if j not in (8, 9) else "B45309")
        x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[x.column_letter].width = w
    ws.row_dimensions[CAB].height = 32
    ws.column_dimensions["A"].hidden = True

    validacoes = []
    r = CAB + 1
    for pai, linhas in servicos.grade(bm):
        if pai is not None:
            ws.cell(r, 2, pai.codigo).font = _f(bold=True)
            ws.cell(r, 3, pai.descricao).font = _f(bold=True)
            for j in range(1, 10):
                ws.cell(r, j).fill = PatternFill("solid", start_color=CINZA)
            r += 1
        for ln in linhas:
            it, bi = ln.item, ln.bm_item
            pct = it.criterio == it.Criterio.PERCENTUAL
            cap = Decimal("100") if pct else it.quantidade
            acumulado = ln.anterior_medida + bi.medida_atual
            valores = [it.pk, it.codigo, it.descricao, "%" if pct else (it.unidade or "un"), float(cap),
                       float(ln.anterior_medida), float(cap - ln.anterior_medida), float(acumulado),
                       bi.observacao or None]
            for j, v in enumerate(valores, start=1):
                x = ws.cell(r, j, v)
                x.font = _f(bold=(j == 8))
                x.border = Border(bottom=fino)
                if j in (5, 6, 7, 8):
                    x.number_format = "#,##0.####"
            ws.cell(r, 3).alignment = Alignment(wrap_text=True, vertical="top")
            for j in (8, 9):
                ws.cell(r, j).fill = PatternFill("solid", start_color=AMARELO)
                ws.cell(r, j).protection = Protection(locked=False)
            dv = DataValidation(type="decimal", operator="between", formula1=f"F{r}", formula2=f"E{r}",
                                allow_blank=True, showErrorMessage=True, errorTitle="Valor fora do limite",
                                error="O acumulado não pode ser menor que o já medido nem maior que o contratado.")
            dv.add(f"H{r}")
            validacoes.append(dv)
            r += 1
    for dv in validacoes:
        ws.add_data_validation(dv)
    ws.freeze_panes = ws.cell(CAB + 1, 4)
    ws.protection.sheet = True
    ws.protection.formatColumns = False
    ws.protection.formatRows = False
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def ler(arquivo):
    """Devolve ({item_id: acumulado}, {item_id: observação}). Linhas sem ID (pacotes) são ignoradas."""
    wb = load_workbook(arquivo, data_only=True)
    if ABA not in wb.sheetnames:
        raise ValueError("Este arquivo não é a planilha de campo do app (aba 'Preencher' não encontrada).")
    ws = wb[ABA]
    cab = None
    for r in range(1, 15):
        if str(ws.cell(r, 1).value or "").strip().upper() == "ID":
            cab = r
            break
    if cab is None:
        raise ValueError("Cabeçalho da planilha de campo não encontrado.")
    medidas, obs = {}, {}
    for r in range(cab + 1, ws.max_row + 1):
        ident = ws.cell(r, 1).value
        if ident in (None, ""):
            continue
        try:
            item_id = int(ident)
        except (TypeError, ValueError):
            continue
        valor = ws.cell(r, 8).value
        medidas[item_id] = "" if valor is None else str(valor)
        obs[item_id] = str(ws.cell(r, 9).value or "")
    return medidas, obs
