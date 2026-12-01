"""Exportação do BM em XLSX no modelo I9TMG (eventograma).

Medições lado a lado, acumulado e saldo; um bloco por empresa que fatura (e o faturamento direto),
cada um com adiantamento, retenção e total a receber; no fim, quanto cada empresa recebe no BM.
Valores medidos por item vêm do app (fonte da verdade); totais, acumulado, saldo e % são fórmulas.
"""
from io import BytesIO

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.properties import PageSetupProperties

from medicoes.eventograma import montar

ESCURO, LARANJA, AMARELO, CINZA, CLARO = "333333", "FF6600", "FFFFCC", "F2F2F2", "FFF4E5"
MOEDA = '#,##0.00;-#,##0.00;"-"'
PCT = '0.00%;-0.00%;"-"'
EVT_PCT = '0.00;-0.00;"-"'
EVT_QTD = '#,##0.##;-#,##0.##;"-"'
fino = Side(style="thin", color="BFBFBF")
pontilhado = Side(style="dotted", color="999999")
grosso = Side(style="medium", color="000000")


def _pct(v):
    return f"{v:.2f}".replace(".", ",") + "%"


def _f(**kw):
    base = dict(name="Arial", size=9)
    base.update(kw)
    return Font(**base)


def _fill(cor):
    return PatternFill("solid", start_color=cor)


def xlsx_padrao(bm) -> bytes:
    ev = montar(bm)
    wb = Workbook()
    ws = wb.active
    ws.title = f"BM{bm.numero:02d}"
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 85

    # ---------------------------------------------------------------- colunas
    # A: marcador oculto (F = item medível) · B código · C descrição · D un · E evento · F total · G peso
    col = {"flag": 1, "cod": 2, "desc": 3, "un": 4, "evt": 5, "total": 6, "peso": 7}
    larg = {1: 2, 2: 8, 3: 46, 4: 5, 5: 10, 6: 16, 7: 8, 8: 1.5}
    proxima = 9
    blocos_col = []  # (evt, pct, valor) por medição
    for _ in ev.colunas:
        blocos_col.append((proxima, proxima + 1, proxima + 2))
        larg.update({proxima: 7, proxima + 1: 8.5, proxima + 2: 14, proxima + 3: 1.5})
        proxima += 4
    acum = (proxima, proxima + 1, proxima + 2)
    larg.update({proxima: 7, proxima + 1: 8.5, proxima + 2: 15, proxima + 3: 1.5})
    proxima += 4
    saldo = (proxima, proxima + 1, proxima + 2)
    larg.update({proxima: 7, proxima + 1: 8.5, proxima + 2: 15, proxima + 3: 1.5})
    proxima += 4
    obs_col = proxima
    larg[obs_col] = 38
    ultima = obs_col
    for c, w in larg.items():
        ws.column_dimensions[L(c)].width = w
    ws.column_dimensions["A"].hidden = True

    def cel(r, c, v=None, **estilo):
        x = ws.cell(r, c)
        if v is not None:
            x.value = v
        for k, val in estilo.items():
            setattr(x, k, val)
        return x

    # ---------------------------------------------------------------- cabeçalho
    contrato, cliente = ev.contrato, ev.contrato.cliente
    empresa = ev.empresa_principal
    dados = [("Cliente:", cliente.razao_social),
             ("Obra:", contrato.projeto or contrato.titulo),
             ("Local:", contrato.local or cliente.unidade or "–"),
             ("Doc.:", f"BOLETIM DE MEDIÇÃO Nº {bm.numero:02d}{' rev. ' + str(bm.revisao) if bm.revisao else ''} · "
                       f"competência {bm.competencia:%m/%Y} · contrato {contrato.codigo}"
                       + (f" · pedido {contrato.pedido_compra}" if contrato.pedido_compra else ""))]
    for i, (rot, val) in enumerate(dados, start=2):
        cel(i, 2, rot, font=_f(bold=True), border=Border(left=fino, top=fino, bottom=fino))
        cel(i, 3, val, font=_f(bold=(i == 2)), border=Border(right=fino, top=fino, bottom=fino))
    cel(2, ultima, f"EMPRESA: {empresa.nome.upper() if empresa else ''}", font=_f(bold=True),
        alignment=Alignment(horizontal="right"))
    if empresa is not None and empresa.logo:
        try:
            from openpyxl.drawing.image import Image as XLImage
            img = XLImage(BytesIO(bytes(empresa.logo)))
            escala = 44 / img.height
            img.height, img.width = 44, int(img.width * escala)
            ws.add_image(img, f"{L(max(ultima - 3, 9))}3")
        except Exception:
            pass  # sem Pillow ou imagem inválida: segue sem logo
    ws.row_dimensions[1].height = 6

    # ---------------------------------------------------------------- títulos das colunas (linhas 7 e 8)
    T1, T2 = 7, 8
    titulo = dict(font=_f(bold=True, color="FFFFFF"), fill=_fill(ESCURO),
                  alignment=Alignment(horizontal="center", vertical="center", wrap_text=True))
    ws.merge_cells(start_row=T1, start_column=2, end_row=T2, end_column=3)
    cel(T1, 2, "DESCRIÇÃO DO SERVIÇO", **titulo)
    for c, txt in ((4, "UN"), (5, "EVENTO"), (6, "TOTAL\n(R$)"), (7, "PESO\n(%)")):
        ws.merge_cells(start_row=T1, start_column=c, end_row=T2, end_column=c)
        cel(T1, c, txt, **titulo)
    grupos = [(c.titulo, c.competencia, trio, c.atual) for c, trio in zip(ev.colunas, blocos_col)]
    grupos += [("ACUMULADO", "", acum, False), ("SALDO", "", saldo, False)]
    for nome, comp, trio, atual in grupos:
        if comp:
            cel(T1 - 1, trio[0], comp + ("  ◄ este BM" if atual else ""), font=_f(size=8, bold=atual, color="666666"))
        ws.merge_cells(start_row=T1, start_column=trio[0], end_row=T1, end_column=trio[2])
        cel(T1, trio[0], nome, **titulo)
        for c, txt in zip(trio, ("EVT", "%", "Valor R$")):
            cel(T2, c, txt, **titulo)
    ws.merge_cells(start_row=T1, start_column=obs_col, end_row=T2, end_column=obs_col)
    cel(T1, obs_col, "OBSERVAÇÃO DO AVANÇO FÍSICO (este BM)", **titulo)
    ws.row_dimensions[T1].height = 18
    ws.row_dimensions[T2].height = 24

    # ---------------------------------------------------------------- blocos
    r = T2 + 2
    laranja = dict(font=_f(bold=True, color="FFFFFF"), fill=_fill(LARANJA))
    refs_receber = {}  # empresa -> lista de linhas "a receber" que somam para ela
    linhas_bloco_total = []
    atual_idx = len(ev.colunas) - 1

    def faixa(row, texto, cor=LARANJA):
        for c in range(2, ultima + 1):
            if c == 8 or (c > 8 and (c - 8) % 4 == 0):
                continue  # colunas de espaçamento ficam brancas
            ws.cell(row, c).fill = _fill(cor)
            ws.cell(row, c).font = _f(bold=True, color="FFFFFF")
        cel(row, 2, texto)

    def moeda(row, c, v):
        return cel(row, c, v, number_format=MOEDA)

    for bl in ev.blocos:
        n, b = bl.numero, bl.bloco
        cab = r
        faixa(cab, f"{n} - {b.nome.upper()}" + ("  (pago pelo cliente direto ao fornecedor)" if b.direto else ""))
        r += 1
        primeira = r
        for ln in bl.linhas:
            it = ln.item
            cel(r, 1, "F" if ln.folha else "P")
            cel(r, 2, it.codigo, font=_f(bold=not ln.folha))
            cel(r, 3, it.descricao, font=_f(bold=not ln.folha), alignment=Alignment(wrap_text=True, vertical="top"))
            if ln.folha:
                pct_item = ln.unidade == "%"
                fmt_evt = EVT_PCT if pct_item else EVT_QTD
                cel(r, 4, ln.unidade)
                cel(r, 5, float(ln.contratado_evt), number_format=fmt_evt)
                cel(r, 6, float(ln.total), number_format=MOEDA, fill=_fill(AMARELO))
                cel(r, 7, f"=IF(${L(6)}${cab}=0,0,F{r}/${L(6)}${cab})", number_format=PCT)
                for i, (ce, cp, cv) in enumerate(blocos_col):
                    c_ = ln.celulas[i]
                    fill = _fill(AMARELO) if ev.colunas[i].atual else None
                    cel(r, ce, float(c_.evt), number_format=fmt_evt, font=_f(bold=True))
                    cel(r, cp, f"=IF($F{r}=0,0,{L(cv)}{r}/$F{r})", number_format=PCT)
                    cel(r, cv, float(c_.valor), number_format=MOEDA)
                    if fill:
                        for c in (ce, cp, cv):
                            ws.cell(r, c).fill = fill
                cel(r, acum[0], "=" + "+".join(f"{L(t[0])}{r}" for t in blocos_col), number_format=fmt_evt,
                    fill=_fill(CLARO))
                cel(r, acum[2], "=" + "+".join(f"{L(t[2])}{r}" for t in blocos_col), number_format=MOEDA,
                    fill=_fill(CLARO))
                cel(r, acum[1], f"=IF($F{r}=0,0,{L(acum[2])}{r}/$F{r})", number_format=PCT, fill=_fill(CLARO))
                cel(r, saldo[0], f"=E{r}-{L(acum[0])}{r}", number_format=fmt_evt, fill=_fill(CLARO))
                cel(r, saldo[2], f"=F{r}-{L(acum[2])}{r}", number_format=MOEDA, fill=_fill(CLARO))
                cel(r, saldo[1], f"=IF($F{r}=0,0,{L(saldo[2])}{r}/$F{r})", number_format=PCT, fill=_fill(CLARO))
                cel(r, obs_col, ln.observacao or None, font=_f(size=8, italic=True),
                    alignment=Alignment(wrap_text=True, vertical="top"))
                for c in range(2, ultima + 1):
                    ws.cell(r, c).border = Border(bottom=pontilhado)
            else:
                # pacote: soma dos itens abaixo dele (marcados com F) até o próximo pacote do mesmo nível
                for c in range(2, ultima + 1):
                    ws.cell(r, c).fill = _fill(CINZA)
            r += 1
        ultima_linha = r - 1
        # pacotes: SUMIF nas linhas seguintes cujo código começa com o do pacote (via faixa contígua)
        for idx, ln in enumerate(bl.linhas):
            if ln.folha:
                continue
            row = primeira + idx
            fim = row
            for j in range(idx + 1, len(bl.linhas)):
                if bl.linhas[j].item.codigo.startswith(ln.item.codigo + "."):
                    fim = primeira + j
                else:
                    break
            if fim > row:
                rng = f"$A${row + 1}:$A${fim}"
                cel(row, 6, f'=SUMIF({rng},"F",F{row + 1}:F{fim})', number_format=MOEDA, font=_f(bold=True))
                for trio in blocos_col + [acum, saldo]:
                    cv = L(trio[2])
                    cel(row, trio[2], f'=SUMIF({rng},"F",{cv}{row + 1}:{cv}{fim})', number_format=MOEDA,
                        font=_f(bold=True))
                    cel(row, trio[1], f"=IF($F{row}=0,0,{cv}{row}/$F{row})", number_format=PCT, font=_f(bold=True))

        # linha do bloco: totais
        if ultima_linha >= primeira:
            rng = f"$A${primeira}:$A${ultima_linha}"
            soma = lambda letra: f'=SUMIF({rng},"F",{letra}{primeira}:{letra}{ultima_linha})'
        else:
            soma = lambda letra: 0
        moeda(cab, 6, soma("F"))
        cel(cab, 7, f"=IF(SUM(F{cab})=0,0,1)", number_format=PCT)
        for trio in blocos_col + [acum, saldo]:
            moeda(cab, trio[2], soma(L(trio[2])))
            cel(cab, trio[1], f"=IF($F{cab}=0,0,{L(trio[2])}{cab}/$F{cab})", number_format=PCT,
                font=_f(bold=True, color="FFFFFF"))
        linhas_bloco_total.append(cab)
        r += 1

        # fechamento do bloco
        l1, l2, l3, l4 = r, r + 1, r + 2, r + 3
        faixa(l1, f"{n}.1 - TOTAL A FATURAR SOBRE MEDIÇÃO")
        moeda(l1, 6, f"=F{cab}")
        rot_am = (f"{n}.2 - (−) ADIANTAMENTO · amortização {_pct(b.pct_amortizacao)}"
                  + (f" (do adiantamento de {bl.principal_nome})" if b.direto and not b.valor_adiantamento else ""))
        faixa(l2, rot_am)
        moeda(l2, 6, -float(b.valor_adiantamento) if b.valor_adiantamento else None)
        faixa(l3, f"{n}.3 - (−) {b.rotulo_retencao.upper()} · {_pct(b.pct_retencao)}")
        moeda(l3, 6, -float(bl.total_retencao) if bl.total_retencao else None)
        if b.direto:
            faixa(l4, f"{n}.4 - DESCONTOS NA NF DE {bl.principal_nome.upper()}")
        else:
            faixa(l4, f"{n}.4 - TOTAL A RECEBER COM DESCONTOS")
        moeda(l4, 6, f"=F{l2}+F{l3}" if b.direto else f"=F{l1}+F{l2}+F{l3}")
        for i, trio in enumerate(blocos_col):
            cv = trio[2]
            moeda(l1, cv, f"={L(cv)}{cab}")
            moeda(l2, cv, -float(bl.amortizacao[i]))
            moeda(l3, cv, -float(bl.retencao[i]))
            moeda(l4, cv, f"={L(cv)}{l2}+{L(cv)}{l3}" if b.direto else f"={L(cv)}{l1}+{L(cv)}{l2}+{L(cv)}{l3}")
        tem_total = {l1: True, l2: bool(b.valor_adiantamento), l3: bool(bl.total_retencao), l4: not b.direto}
        for row in (l1, l2, l3, l4):
            moeda(row, acum[2], "=" + "+".join(f"{L(t[2])}{row}" for t in blocos_col))
            if tem_total[row]:
                moeda(row, saldo[2], f"=F{row}-{L(acum[2])}{row}")
        dono = (b.empresa.nome if b.empresa and not b.direto else bl.principal_nome)
        refs_receber.setdefault(dono, []).append(l4)
        r = l4 + 2

    # ---------------------------------------------------------------- fechamento geral
    faixa(r, "TOTAL DO CONTRATO (MEDIÇÃO)", ESCURO)
    moeda(r, 6, "=" + "+".join(f"F{x}" for x in linhas_bloco_total) if linhas_bloco_total else 0)
    for trio in blocos_col + [acum, saldo]:
        moeda(r, trio[2], "=" + "+".join(f"{L(trio[2])}{x}" for x in linhas_bloco_total) if linhas_bloco_total else 0)
        cel(r, trio[1], f"=IF($F{r}=0,0,{L(trio[2])}{r}/$F{r})", number_format=PCT,
            font=_f(bold=True, color="FFFFFF"))
    r += 2
    linha_dd = None
    if any(ev.desconto_direto):
        linha_dd = r
        faixa(r, "(−) DESCONTO DIRETO · NFs de terceiros", ESCURO)
        for i, trio in enumerate(blocos_col):
            moeda(r, trio[2], -float(ev.desconto_direto[i]))
        moeda(r, acum[2], "=" + "+".join(f"{L(t[2])}{r}" for t in blocos_col))
        r += 2
    principal_nome = ev.blocos[0].principal_nome if ev.blocos else ""
    for nome, valores in ev.receber:
        faixa(r, f"VALOR A RECEBER PELA {nome.upper()} NESTE BM", ESCURO)
        refs = refs_receber.get(nome, [])
        for trio in blocos_col:
            partes = [f"{L(trio[2])}{x}" for x in refs]
            if linha_dd and nome == principal_nome:
                partes.append(f"{L(trio[2])}{linha_dd}")
            moeda(r, trio[2], "=" + "+".join(partes) if partes else 0)
        moeda(r, acum[2], "=" + "+".join(f"{L(t[2])}{r}" for t in blocos_col))
        for c in (blocos_col[atual_idx][2],):
            ws.cell(r, c).border = Border(top=grosso, bottom=grosso, left=grosso, right=grosso)
        r += 1
    r += 3

    # ---------------------------------------------------------------- assinaturas e rodapé
    meio = max(acum[0], 12)
    cel(r, 3, "_" * 45, font=_f(color="666666"), alignment=Alignment(horizontal="center"))
    cel(r, meio, "_" * 45, font=_f(color="666666"))
    cel(r + 1, 3, (empresa.nome if empresa else "EMPRESA").upper(), font=_f(bold=True),
        alignment=Alignment(horizontal="center"))
    cel(r + 1, meio, cliente.razao_social.upper(), font=_f(bold=True))
    cel(r + 2, 3, contrato.assinatura_empresa or "Nome / data", font=_f(color="444444"),
        alignment=Alignment(horizontal="center"))
    cel(r + 2, meio, contrato.assinatura_cliente or "Nome / data", font=_f(color="444444"))

    hist = r + 5
    cel(hist, 2, "Histórico deste BM", font=_f(bold=True))
    for i, e in enumerate(bm.eventos.select_related("usuario"), start=1):
        quem = (e.usuario.get_full_name() or e.usuario.username) if e.usuario else "sistema"
        cel(hist + i, 2, f"{timezone.localtime(e.quando):%d/%m/%Y %H:%M} · {e.para_rotulo} · {quem}"
                         + (f" · {e.comentario}" if e.comentario else ""), font=_f(size=8, color="666666"))

    ws.freeze_panes = ws.cell(T2 + 1, 8)
    ws.print_title_rows = f"{T1}:{T2}"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.oddFooter.left.text = f"{contrato.codigo} · BM{bm.numero:02d} · gerado em {timezone.localtime():%d/%m/%Y %H:%M}"
    ws.oddFooter.right.text = "Página &P de &N"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
