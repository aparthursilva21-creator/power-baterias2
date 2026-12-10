import streamlit as st
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
import os
from io import BytesIO
from supabase import create_client, Client
from notinha_whatsapp import painel_whatsapp

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    REPORTLAB_DISPONIVEL = True
except ImportError:
    REPORTLAB_DISPONIVEL = False

def obter_agora_brasilia():
    return datetime.now(ZoneInfo("America/Sao_Paulo"))

st.set_page_config(
    page_title="Power Baterias",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilização Dark + Responsividade Mobile
st.markdown("""
    <style>
    .stApp {
        background-color: #0d0f12;
        color: #e6e6e6;
    }
    h1, h2, h3 {
        color: #39ff14 !important;
        font-weight: 800 !important;
    }
    .stButton>button {
        background-color: #28a745 !important;
        color: #ffffff !important;
        font-weight: bold !important;
        border-radius: 8px !important;
        border: none !important;
        padding: 10px 18px !important;
        width: 100% !important;
    }
    .stButton>button:hover {
        background-color: #39ff14 !important;
        color: #000000 !important;
    }
    [data-testid="stMetricValue"] {
        color: #39ff14 !important;
        font-size: 1.8rem !important;
        font-weight: bold !important;
    }
    section[data-testid="stSidebar"] {
        background-color: #16191e !important;
        border-right: 1px solid #28a745;
    }
    @media (max-width: 768px) {
        .stApp {
            padding: 5px !important;
        }
        [data-testid="column"] {
            width: 100% !important;
            flex: 1 1 100% !important;
            min-width: 100% !important;
            margin-bottom: 10px !important;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.4rem !important;
        }
        .stDataFrame {
            font-size: 12px !important;
        }
    }
    </style>
""", unsafe_allow_html=True)

# --- CONEXÃO COM SUPABASE ---
SUPABASE_URL = "https://pzyxmzhfqzfebzxpgkyy.supabase.co"
SUPABASE_KEY = "sb_publishable_aKrPEl7lz13LDqTSKcRghg_3Wugc8Ul"

@st.cache_resource
def init_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = init_supabase()

USUARIOS = {
    "arthur": {"senha": "963258", "perfil": "ADM", "nome": "Arthur"},
    "sandro": {"senha": "963258", "perfil": "ADM", "nome": "Sandro"},
    "pedro": {"senha": "Pedro1234", "perfil": "Vendedor", "nome": "Pedro"},
    "wanderson": {"senha": "venda123", "perfil": "Vendedor", "nome": "Wanderson"},
    "logs": {"senha": "Sandro123", "perfil": "LOGS", "nome": "Auditor Logs"},
}

CATEGORIAS_BASE = [
    "36Ah 40Ah 45Ah 48Ah",
    "60Ah",
    "70Ah",
    "75Ah",
    "40Ah Slim JD",
    "72Ah EFB Start Stop",
    "90Ah"
]

def registrar_log(acao, detalhes, nivel="INFO"):
    try:
        dt_agora = obter_agora_brasilia().strftime("%d/%m/%Y %H:%M:%S")
        usr_nome = st.session_state.get("vendedor_nome", "Sistema")
        payload = {
            "data_hora": dt_agora,
            "usuario": usr_nome,
            "acao": acao,
            "detalhes": detalhes,
            "nivel": nivel
        }
        res = supabase.table("logs").insert(payload).execute()
        if res.data:
            st.toast("Log gravado com sucesso!", icon="📋")
    except Exception as e:
        st.error(f"Erro ao salvar log: {e}")

def obter_todas_categorias():
    try:
        res = supabase.table("produtos").select("categoria").execute()
        cats_banco = [r['categoria'] for r in res.data if r.get('categoria')]
        lista_final = sorted(list(set(CATEGORIAS_BASE + cats_banco)))
        return lista_final
    except Exception:
        return CATEGORIAS_BASE

def gerador_pdf_nota(dados):
    if not REPORTLAB_DISPONIVEL:
        return None
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []
    styles = getSampleStyleSheet()
    header_title = ParagraphStyle('HeaderTitle', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor('#28a745'), alignment=0)
    nf_title = ParagraphStyle('NFTitle', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor('#000000'), alignment=2)
    body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontSize=9, leading=12)
    body_bold = ParagraphStyle('BodyBold', parent=styles['Normal'], fontSize=9, leading=12, fontName='Helvetica-Bold')

    topo = [
        [
            Paragraph("<b>POWER BATERIAS</b><br/><font size=8 color='#555555'>AUTOMOTIVAS E UTILITÁRIOS</font>", header_title),
            Paragraph(f"<b>COMPROVANTE DE VENDA</b><br/><b>Nº: #{dados.get('id', 0):06d}</b><br/>Data: {dados.get('data_hora', '')}", nf_title)
        ]
    ]
    story.append(Table(topo, colWidths=[320, 220]))
    story.append(Spacer(1, 10))

    dados_cliente = [
        [Paragraph("<b>DADOS DO CLIENTE E VEÍCULO</b>", ParagraphStyle('H', parent=body_bold, textColor=colors.white)), ""],
        [Paragraph(f"<b>Cliente:</b> {dados.get('cliente_nome', '')}", body_style), Paragraph(f"<b>CPF/CNPJ:</b> {dados.get('cliente_cpf', '')}", body_style)],
        [Paragraph(f"<b>Veículo:</b> {dados.get('veiculo_modelo', '')}", body_style), Paragraph(f"<b>Placa:</b> {dados.get('veiculo_placa', '')}", body_style)],
        [Paragraph(f"<b>Nº Série Bateria:</b> {dados.get('numero_serie', '')}", body_style), Paragraph(f"<b>Vendedor:</b> {dados.get('vendedor', '')}", body_style)],
    ]
    t_cli = Table(dados_cliente, colWidths=[270, 270])
    t_cli.setStyle(TableStyle([
        ('SPAN', (0,0), (1,0)),
        ('BACKGROUND', (0,0), (1,0), colors.HexColor('#16191e')),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8f9fa')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#28a745')),
        ('INNERGRID', (0,1), (-1,-1), 0.5, colors.HexColor('#e0e0e0')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_cli)
    story.append(Spacer(1, 12))

    desc_val = dados.get('desconto', 0.0) or 0.0
    desc_ajuste = f"R$ {abs(desc_val):.2f}" if desc_val >= 0 else f"+ R$ {abs(desc_val):.2f}"
    p_orig = dados.get('preco_original', dados.get('valor_total', 0.0)) or 0.0

    table_prod = [
        [Paragraph("<b>Item / Descrição</b>", body_bold), Paragraph("<b>Amp</b>", body_bold), Paragraph("<b>Qtd</b>", body_bold), Paragraph("<b>Preço Unit.</b>", body_bold), Paragraph("<b>Ajuste</b>", body_bold), Paragraph("<b>Total</b>", body_bold)],
        [
            Paragraph(str(dados.get('produto_nome', '')), body_style),
            Paragraph(f"{dados.get('amperagem', 0)}Ah", body_style),
            Paragraph(str(dados.get('quantidade', 1)), body_style),
            Paragraph(f"R$ {p_orig:.2f}", body_style),
            Paragraph(desc_ajuste, body_style),
            Paragraph(f"<b>R$ {dados.get('valor_total', 0.0):.2f}</b>", body_style)
        ]
    ]
    t_prod = Table(table_prod, colWidths=[220, 50, 40, 75, 65, 90])
    t_prod.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#28a745')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cccccc')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_prod)
    story.append(Spacer(1, 10))

    forma_pgto_str = dados.get('forma_pagamento', '')
    if forma_pgto_str == "Cartão de Crédito" and dados.get('parcelas'):
        forma_pgto_str += f" ({dados.get('parcelas')})"

    pag_info = [
        [
            Paragraph(f"<b>Forma de Pagamento:</b> {forma_pgto_str}", body_style),
            Paragraph(f"<b>VALOR TOTAL: R$ {dados.get('valor_total', 0.0):.2f}</b>", ParagraphStyle('Tot', parent=body_bold, fontSize=11, alignment=2))
        ]
    ]
    t_pag = Table(pag_info, colWidths=[300, 240])
    t_pag.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#eef9f1')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#28a745')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_pag)

    doc.build(story)
    buffer.seek(0)
    return buffer

def gerador_pdf_caixa(data_ref, df_vendas, total_faturado):
    if not REPORTLAB_DISPONIVEL:
        return None
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []
    styles = getSampleStyleSheet()
    header_title = ParagraphStyle('HeaderTitle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#28a745'), alignment=0)
    body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontSize=9, leading=12)
    body_bold = ParagraphStyle('BodyBold', parent=styles['Normal'], fontSize=9, leading=12, fontName='Helvetica-Bold')

    topo = [
        [
            Paragraph("<b>POWER BATERIAS - FECHAMENTO DE CAIXA</b>", header_title),
            Paragraph(f"<b>Data:</b> {data_ref}<br/><b>Emissão:</b> {obter_agora_brasilia().strftime('%H:%M:%S')}", body_style)
        ]
    ]
    story.append(Table(topo, colWidths=[340, 200]))
    story.append(Spacer(1, 15))

    story.append(Paragraph(f"<b>FATURAMENTO TOTAL DO DIA: R$ {total_faturado:.2f}</b>", ParagraphStyle('Tot', parent=body_bold, fontSize=12, textColor=colors.HexColor('#28a745'))))
    story.append(Spacer(1, 10))

    table_data = [[Paragraph("<b>ID</b>", body_bold), Paragraph("<b>Vendedor</b>", body_bold), Paragraph("<b>Cliente</b>", body_bold), Paragraph("<b>Produto</b>", body_bold), Paragraph("<b>Pagamento</b>", body_bold), Paragraph("<b>Total</b>", body_bold)]]
    
    for _, r in df_vendas.iterrows():
        pgto_texto = str(r['forma_pagamento'])
        if pgto_texto == "Cartão de Crédito" and r.get('parcelas'):
            pgto_texto += f" ({r['parcelas']})"

        table_data.append([
            Paragraph(str(r['id']), body_style),
            Paragraph(str(r['vendedor']), body_style),
            Paragraph(str(r['cliente_nome']), body_style),
            Paragraph(str(r['produto_nome']), body_style),
            Paragraph(pgto_texto, body_style),
            Paragraph(f"R$ {float(r['valor_total']):.2f}", body_style)
        ])

    t_vendas = Table(table_data, colWidths=[30, 80, 110, 140, 100, 80])
    t_vendas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#16191e')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cccccc')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_vendas)

    doc.build(story)
    buffer.seek(0)
    return buffer

def gerador_pdf_mensal(mes_ano, df_mes, total_fat, qtd_bat):
    if not REPORTLAB_DISPONIVEL:
        return None
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []
    styles = getSampleStyleSheet()
    header_title = ParagraphStyle('HeaderTitle', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor('#28a745'), alignment=1)
    body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontSize=10, leading=14)
    body_bold = ParagraphStyle('BodyBold', parent=styles['Normal'], fontSize=10, leading=14, fontName='Helvetica-Bold')

    story.append(Paragraph(f"<b>POWER BATERIAS - RELATÓRIO MENSAL DE VENDAS ({mes_ano})</b>", header_title))
    story.append(Spacer(1, 20))
    
    # Resumo do Mês
    resumo_data = [
        [Paragraph("<b>Faturamento Total:</b>", body_bold), Paragraph(f"R$ {total_fat:.2f}", body_style)],
        [Paragraph("<b>Total de Baterias Vendidas:</b>", body_bold), Paragraph(f"{qtd_bat} unidades", body_style)],
        [Paragraph("<b>Ticket Médio:</b>", body_bold), Paragraph(f"R$ {(total_fat/qtd_bat if qtd_bat > 0 else 0):.2f}", body_style)]
    ]
    t_resumo = Table(resumo_data, colWidths=[200, 150])
    t_resumo.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8f9fa')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#28a745')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_resumo)
    story.append(Spacer(1, 20))
    
    story.append(Paragraph("<b>Baterias Mais Vendidas no Período:</b>", body_bold))
    story.append(Spacer(1, 10))
    
    table_data = [[Paragraph("<b>Modelo / Bateria</b>", body_bold), Paragraph("<b>Qtd Vendida</b>", body_bold), Paragraph("<b>Faturamento Gerado</b>", body_bold)]]
    
    df_agrupado = df_mes.groupby("produto_nome").agg(Quantidade=("quantidade", "sum"), Faturamento=("valor_total", "sum")).reset_index().sort_values(by="Quantidade", ascending=False)
    
    for _, r in df_agrupado.iterrows():
        table_data.append([str(r['produto_nome']), str(r['Quantidade']), f"R$ {float(r['Faturamento']):.2f}"])
        
    t_vendas = Table(table_data, colWidths=[250, 100, 150])
    t_vendas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#16191e')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cccccc')),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_vendas)
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def cancelar_venda(id_venda, produto_nome, quantidade):
    prod = supabase.table("produtos").select("quantidade").eq("nome", produto_nome).execute()
    if prod.data:
        nova_qtd = prod.data[0]["quantidade"] + quantidade
        supabase.table("produtos").update({"quantidade": nova_qtd}).eq("nome", produto_nome).execute()
    supabase.table("vendas").delete().eq("id", id_venda).execute()
    
    # Grava no log
    registrar_log(
        acao="Cancelamento de Venda",
        detalhes=f"Cancelou a Venda #{id_venda} ({produto_nome}). Retornou {quantidade} un ao estoque.",
        nivel="PERIGO"
    )

# --- LOGIN ---
if "logado" not in st.session_state:
    st.session_state["logado"] = False
    st.session_state["perfil"] = None
    st.session_state["vendedor_nome"] = ""
    st.session_state["usuario_key"] = ""

if not st.session_state["logado"]:
    if os.path.exists("lgo.png"):
        st.image("logo.png", width=300)
    else:
        st.markdown("<h1 style='text-align: center;'>HELIAR POWER BATERIAS</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #39ff14;'>DISK BATERIAS: (61) 99519-1090</p>", unsafe_allow_html=True)
    st.write("---")
    
    _, col2, _ = st.columns([1, 1.2, 1])
    with col2:
        st.subheader("Acesso ao Sistema")
        usuario_input = st.text_input("Usuário").strip().lower()
        senha_input = st.text_input("Senha", type="password").strip()
        if st.button("Entrar", use_container_width=True):
            if usuario_input in USUARIOS and USUARIOS[usuario_input]["senha"] == senha_input:
                dados_usr = USUARIOS[usuario_input]
                st.session_state["logado"] = True
                st.session_state["perfil"] = dados_usr["perfil"]
                st.session_state["vendedor_nome"] = dados_usr["nome"]
                st.session_state["usuario_key"] = usuario_input
                st.rerun()
            else:
                st.error("Usuário ou senha incorretos!")
    st.stop()

# --- MODAIS DE CONFIRMAÇÃO ---
@st.dialog("Venda Finalizada! 🟢")
def modal_gerar_pdf(dados_venda):
    st.write(f"**Cliente:** {dados_venda['cliente_nome']}")
    st.write(f"**Bateria:** {dados_venda['produto_nome']}")
    st.write(f"**Valor Total:** R$ {dados_venda['valor_total']:.2f}")
    if REPORTLAB_DISPONIVEL:
        pdf_bytes = gerador_pdf_nota(dados_venda).getvalue()
        nome_arquivo = f"Power_Baterias_nota_{dados_venda['id']}.pdf"
        st.download_button("📄 Baixar comprovante (PDF)", data=pdf_bytes, file_name=nome_arquivo, mime="application/pdf", use_container_width=True)
        painel_whatsapp(dados_venda, pdf_bytes, nome_arquivo, SUPABASE_URL, SUPABASE_KEY)
    else:
        st.error("A geração de PDF está indisponível.")

@st.dialog("Confirmar Alterações da Bateria ⚠")
def modal_confirmar_edicao_bateria(id_sel, novos_dados):
    st.warning("Deseja realmente atualizar esta bateria?")
    st.write(f"**Modelo:** {novos_dados['nome']}")
    st.write(f"**Categoria:** {novos_dados['categoria']}")
    st.write(f"**Preço:** R$ {novos_dados['preco']:.2f}")
    st.write(f"**Estoque:** {novos_dados['quantidade']} un")
    
    if st.button("Sim, Confirmar Alteração", use_container_width=True):
        supabase.table("produtos").update(novos_dados).eq("id", id_sel).execute()
        st.toast("Bateria atualizada no Supabase!", icon="✅")
        
        # Grava no log
        registrar_log(
            acao="Edição de Bateria",
            detalhes=f"Atualizou bateria ID {id_sel} ({novos_dados['nome']}): Categoria='{novos_dados['categoria']}', Preço=R$ {novos_dados['preco']:.2f}, Estoque={novos_dados['quantidade']}",
            nivel="AVISO"
        )
        st.rerun()

@st.dialog("Confirmar Exclusão de Bateria 🔴")
def modal_confirmar_exclusao_bateria(id_sel, nome_bateria):
    st.error(f"Deseja realmente excluir a bateria ID {id_sel} - {nome_bateria}?")
    if st.button("Sim, Excluir Bateria", use_container_width=True):
        supabase.table("produtos").delete().eq("id", id_sel).execute()
        st.toast("Bateria excluída!", icon="🗑")
        
        # Grava no log
        registrar_log(
            acao="Exclusão de Bateria",
            detalhes=f"Excluiu permanentemente a bateria ID {id_sel} ({nome_bateria}).",
            nivel="PERIGO"
        )
        st.rerun()

@st.dialog("Confirmar Cancelamento de Venda 🔴")
def modal_confirmar_cancelamento_venda(id_venda, produto_nome, quantidade):
    st.error(f"Deseja realmente cancelar a Venda #{id_venda} ({produto_nome})?")
    st.write("O estoque será devolvido automaticamente.")
    if st.button("Sim, Cancelar Venda", use_container_width=True):
        cancelar_venda(id_venda, produto_nome, quantidade)
        st.toast("Venda cancelada!", icon="✅")
        st.rerun()

@st.dialog("Editar Venda #{venda_id} ✏️")
def modal_editar_venda(venda_dict):
    venda_id = venda_dict['id']
    st.subheader(f"Editando Venda #{venda_id}")
    
    e_cliente = st.text_input("Cliente", value=str(venda_dict.get('cliente_nome', '')))
    e_cpf = st.text_input("CPF / CNPJ", value=str(venda_dict.get('cliente_cpf', '')))
    e_modelo = st.text_input("Veículo", value=str(venda_dict.get('veiculo_modelo', '')))
    e_placa = st.text_input("Placa", value=str(venda_dict.get('veiculo_placa', '')))
    e_serie = st.text_input("Nº Série", value=str(venda_dict.get('numero_serie', '')))
    
    col_a, col_b = st.columns(2)
    e_total = col_a.number_input("Valor Total (R$)", value=float(venda_dict.get('valor_total', 0.0)))
    
    pgto_atual = venda_dict.get('forma_pagamento', 'PIX')
    e_pag = col_b.selectbox("Pagamento", ["PIX", "Cartão de Crédito", "Cartão de Débito", "Dinheiro"], index=["PIX", "Cartão de Crédito", "Cartão de Débito", "Dinheiro"].index(pgto_atual) if pgto_atual in ["PIX", "Cartão de Crédito", "Cartão de Débito", "Dinheiro"] else 0)
    
    e_parcelas = "1x"
    if e_pag == "Cartão de Crédito":
        parc_lista = [f"{i}x" for i in range(1, 13)]
        parc_atual = venda_dict.get('parcelas', '1x')
        idx_p = parc_lista.index(parc_atual) if parc_atual in parc_lista else 0
        e_parcelas = st.selectbox("Parcelas (Cartão de Crédito)", parc_lista, index=idx_p)

    if st.button("Salvar Edição da Venda", use_container_width=True):
        payload = {
            "cliente_nome": e_cliente,
            "cliente_cpf": e_cpf,
            "veiculo_modelo": e_modelo,
            "veiculo_placa": e_placa.upper(),
            "numero_serie": e_serie.upper(),
            "valor_total": float(e_total),
            "forma_pagamento": e_pag,
            "parcelas": e_parcelas
        }
        supabase.table("vendas").update(payload).eq("id", venda_id).execute()
        st.toast("Venda atualizada com sucesso!", icon="✅")
        
        # Grava no log
        registrar_log(
            acao="Edição de Venda",
            detalhes=f"Editou Venda #{venda_id}: Cliente='{e_cliente}', Valor=R$ {e_total:.2f}, Pgto={e_pag} ({e_parcelas})",
            nivel="AVISO"
        )
        st.rerun()

# --- MENU LATERAL ---
if os.path.exists("logo.png"):
    st.sidebar.image("logo.png", use_container_width=True)
else:
    st.sidebar.markdown("## POWER BATERIAS")

st.sidebar.caption("DISK BATERIAS: (61) 99519-1090")

if st.session_state["perfil"] == "LOGS":
    opcoes_menu = ["Auditoria & Logs"]
elif st.session_state["perfil"] == "ADM":
    opcoes_menu = ["Nova Venda", "Estoque Organizado", "Consultar Garantia", "Editar Baterias", "Histórico", "Caixa Diário", "Relatório Mensal", "Painel ADM"]
else:
    opcoes_menu = ["Nova Venda", "Estoque Organizado", "Consultar Garantia"]

if "pagina_atual" not in st.session_state or st.session_state["pagina_atual"] not in opcoes_menu:
    st.session_state["pagina_atual"] = opcoes_menu[0]

menu = st.sidebar.radio("Navegação", opcoes_menu, key="pagina_atual")

st.sidebar.write("---")
st.sidebar.markdown(f"🟢 **Conectado:** {st.session_state['vendedor_nome']} ({st.session_state['perfil']})")
if st.sidebar.button("Sair", use_container_width=True):
    st.session_state["logado"] = False
    st.rerun()

# --- ABA 1: NOVA VENDA (COM INTERAÇÃO EM TEMPO REAL) ---
if menu == "Nova Venda":
    st.header("Lançamento de Venda")
    res = supabase.table("produtos").select("id, categoria, nome, amperagem, preco, quantidade, meses_garantia, veiculo").execute()
    df_prods = pd.DataFrame(res.data)

    if df_prods.empty:
        st.warning("Nenhuma bateria cadastrada no estoque!")
    else:
        opcoes_prods = [""] + [f"ID {row['id']} | {row['nome']} - R$ {float(row['preco']):.2f} (Estoque: {int(row['quantidade'])})" for _, row in df_prods.iterrows()]
        prod_sel_str = st.selectbox("Selecione a Bateria", opcoes_prods, index=0)
        
        if prod_sel_str != "":
            id_prod = int(prod_sel_str.split(" ")[1])
            dados_p = df_prods[df_prods['id'] == id_prod].iloc[0]
            st.write("---")
            
            col1, col2 = st.columns(2)
            with col1:
                qtd = st.number_input("Quantidade *", min_value=1, value=1)
                preco_base = float(dados_p['preco'])
                preco_tabela_total = preco_base * qtd
                st.info(f"Preço Tabela (Unidade): R$ {preco_base:.2f}")
                
                valor_final = st.number_input("Valor Final Praticado (R$) *", value=float(preco_tabela_total), step=5.0)
                ajuste_desconto = preco_tabela_total - valor_final
                
                if ajuste_desconto > 0:
                    st.caption(f"💡 Desconto concedido: R$ {ajuste_desconto:.2f}")
                elif ajuste_desconto < 0:
                    st.caption(f"💡 Acréscimo aplicado: R$ {abs(ajuste_desconto):.2f}")

                vendedor = st.text_input("Vendedor *", value=st.session_state.get("vendedor_nome", ""))
                
                # Forma de Pagamento Instantânea
                pagamento = st.selectbox("Pagamento *", ["PIX", "Cartão de Crédito", "Cartão de Débito", "Dinheiro"], key="forma_pgto_sel")
                
                # Aparece na hora se for Cartão de Crédito!
                parcelas = "1x"
                if pagamento == "Cartão de Crédito":
                    parcelas = st.selectbox("Em quantas vezes?", [f"{i}x" for i in range(1, 13)], key="parcelas_sel")

            with col2:
                cliente = st.text_input("Cliente")
                cpf = st.text_input("CPF / CNPJ")
                veiculo_mod = st.text_input("Modelo do Veículo *", value=str(dados_p.get('veiculo') or ''))
                placa = st.text_input("Placa")
                serie = st.text_input("Nº Série Bateria")

            # Alternador de Data Instantâneo para ADM
            agora = obter_agora_brasilia()
            dt_venda_final = agora.strftime("%d/%m/%Y %H:%M:%S")
            if st.session_state.get("perfil") == "ADM":
                st.write("---")
                alterar_data = st.checkbox("Deseja alterar a data/hora da venda? (Exclusivo ADM)", key="chk_alterar_data")
                if alterar_data:
                    col_dt1, col_dt2 = st.columns(2)
                    data_custom = col_dt1.date_input("Data da Venda", agora, key="dt_custom")
                    hora_custom = col_dt2.time_input("Hora da Venda", agora.time(), key="hr_custom")
                    dt_venda_final = f"{data_custom.strftime('%d/%m/%Y')} {hora_custom.strftime('%H:%M:%S')}"

            st.write("")
            if st.button("Concluir Venda 🚀", use_container_width=True):
                if not vendedor.strip() or not veiculo_mod.strip():
                    st.error("Preencha Vendedor e Veículo!")
                else:
                    nova_qtd = int(dados_p['quantidade']) - qtd
                    supabase.table("produtos").update({"quantidade": nova_qtd}).eq("id", id_prod).execute()
                    
                    venda_payload = {
                        "data_hora": dt_venda_final,
                        "vendedor": vendedor.strip(),
                        "produto_nome": dados_p['nome'],
                        "quantidade": int(qtd),
                        "preco_original": float(preco_base),
                        "desconto": float(ajuste_desconto),
                        "valor_total": float(valor_final),
                        "forma_pagamento": pagamento,
                        "cliente_nome": cliente or "Consumidor Não Identificado",
                        "cliente_cpf": cpf or "Não Informado",
                        "veiculo_placa": placa.upper() or "Não Informado",
                        "veiculo_modelo": veiculo_mod.strip(),
                        "numero_serie": serie.upper() or "Não Informado",
                        "parcelas": parcelas,
                        "amperagem": int(dados_p['amperagem']),
                        "meses_garantia": int(dados_p['meses_garantia'])
                    }
                    insert_res = supabase.table("vendas").insert(venda_payload).execute()
                    id_venda = insert_res.data[0]['id'] if insert_res.data else 0

                    modal_gerar_pdf({'id': id_venda, 'data_hora': dt_venda_final, 'vendedor': vendedor.strip(), 'cliente_nome': cliente or "Consumidor Não Identificado", 'cliente_cpf': cpf or "Não Informado", 'veiculo_placa': placa.upper() or "Não Informado", 'veiculo_modelo': veiculo_mod.strip(), 'numero_serie': serie.upper() or "Não Informado", 'produto_nome': dados_p['nome'], 'amperagem': dados_p['amperagem'], 'quantidade': qtd, 'preco_original': preco_base, 'desconto': ajuste_desconto, 'valor_total': valor_final, 'forma_pagamento': pagamento, 'parcelas': parcelas, 'meses_garantia': dados_p['meses_garantia']})

# --- ABA 2: ESTOQUE ORGANIZADO ---
elif menu == "Estoque Organizado":
    st.header("Estoque Geral por Categoria")
    res = supabase.table("produtos").select("id, categoria, nome, marca, amperagem, preco, quantidade, meses_garantia").order("categoria").order("id").execute()
    df_estoque = pd.DataFrame(res.data)
    
    if not df_estoque.empty:
        df_estoque.columns = ['ID', 'Categoria', 'Modelo', 'Marca', 'Amperagem (Ah)', 'Preço (R$)', 'Estoque', 'Garantia (Meses)']
        
        categorias_existentes = sorted(df_estoque['Categoria'].dropna().unique().tolist())
        cat_filtro = st.selectbox("Filtrar por Categoria", ["Todas"] + categorias_existentes)
        
        cats_para_exibir = categorias_existentes if cat_filtro == "Todas" else [cat_filtro]

        for cat in cats_para_exibir:
            st.markdown(f"### 🔋 Categoria: {cat}")
            df_cat = df_estoque[df_estoque['Categoria'] == cat].drop(columns=['Categoria'])
            st.dataframe(df_cat, use_container_width=True, hide_index=True)
            st.write("")
    else:
        st.info("Nenhuma bateria cadastrada no estoque.")

# --- ABA 3: CONSULTAR GARANTIA ---
elif menu == "Consultar Garantia":
    st.header("Consulta de Garantias")
    res_v = supabase.table("vendas").select("*").order("id", desc=True).execute()
    df_v = pd.DataFrame(res_v.data)

    if df_v.empty:
        st.info("Nenhuma venda realizada até o momento.")
    else:
        busca = st.text_input("Digite CPF, Placa, Nº de Série, Modelo do Veículo ou Nome do Cliente:")
        df_exibir = df_v
        
        if busca.strip():
            df_exibir = df_v[
                df_v['cliente_nome'].str.contains(busca, case=False, na=False) |
                df_v['cliente_cpf'].str.contains(busca, case=False, na=False) |
                df_v['veiculo_placa'].str.contains(busca, case=False, na=False) |
                df_v['numero_serie'].str.contains(busca, case=False, na=False) |
                df_v['veiculo_modelo'].str.contains(busca, case=False, na=False)
            ]

        st.subheader("Últimas Vendas / Status da Garantia")
        
        agora_sp = obter_agora_brasilia()
        for _, r in df_exibir.iterrows():
            dt_venda_str = r['data_hora']
            meses_gar = int(r.get('meses_garantia', 12) or 12)
            
            try:
                dt_venda = datetime.strptime(dt_venda_str.split()[0], "%d/%m/%Y")
                meses_passados = (agora_sp.year - dt_venda.year) * 12 + (agora_sp.month - dt_venda.month)
                meses_restantes = meses_gar - meses_passados
                
                if meses_restantes > 0:
                    status_garantia = f"🟢 Garantia Válida ({meses_restantes} meses restantes)"
                else:
                    status_garantia = "🔴 Garantia Expirada"
            except Exception:
                status_garantia = f"🟡 Garantia de {meses_gar} meses"

            with st.expander(f"Venda #{r['id']} - {r['cliente_nome']} | {r['produto_nome']} ({status_garantia})"):
                col_a, col_b, col_c = st.columns(3)
                col_a.write(f"**Data da Venda:** {r['data_hora']}")
                col_a.write(f"**Vendedor Responsável:** {r['vendedor']}")
                col_a.write(f"**Cliente:** {r['cliente_nome']}")
                
                col_b.write(f"**CPF / CNPJ:** {r['cliente_cpf']}")
                col_b.write(f"**Veículo / Placa:** {r['veiculo_modelo']} - {r['veiculo_placa']}")
                col_b.write(f"**Nº Série Bateria:** {r['numero_serie']}")

                pgto_detalhado = r['forma_pagamento']
                if pgto_detalhado == "Cartão de Crédito" and r.get('parcelas'):
                    pgto_detalhado += f" ({r['parcelas']})"

                col_c.write(f"**Bateria:** {r['produto_nome']}")
                col_c.write(f"**Forma Pagamento:** {pgto_detalhado}")
                col_c.write(f"**Status:** {status_garantia}")

# --- ABA 4: EDITAR BATERIAS ---
elif menu == "Editar Baterias" and st.session_state["perfil"] == "ADM":
    st.header("Editar ou Excluir Baterias")
    res = supabase.table("produtos").select("*").order("id").execute()
    df_prods = pd.DataFrame(res.data)

    if df_prods.empty:
        st.info("Nenhuma bateria cadastrada.")
    else:
        opcoes = ["-- Selecione --"] + [f"ID {row['id']} - {row['nome']}" for _, row in df_prods.iterrows()]
        sel = st.selectbox("Escolha a bateria para editar:", opcoes)
        
        if sel != "-- Selecione --":
            id_sel = int(sel.split(" ")[1])
            item = df_prods[df_prods['id'] == id_sel].iloc[0]

            lista_cats = obter_todas_categorias()
            cat_atual = str(item.get('categoria', '60Ah'))
            idx_cat = lista_cats.index(cat_atual) if cat_atual in lista_cats else 0

            col_cat, col_nome = st.columns(2)
            e_categoria_sel = col_cat.selectbox("Categoria", lista_cats + ["+ Criar Nova Categoria"], index=idx_cat, key="edit_cat_sel")
            
            if e_categoria_sel == "+ Criar Nova Categoria":
                e_categoria = col_cat.text_input("Nome da Nova Categoria", key="edit_cat_new")
            else:
                e_categoria = e_categoria_sel

            e_nome = col_nome.text_input("Nome do Modelo", value=item['nome'])

            col1, col2, col3 = st.columns(3)
            e_marca = col1.text_input("Marca", value=str(item.get('marca', '')))
            e_preco = col2.number_input("Preço R$", value=float(item['preco']))
            e_qtd = col3.number_input("Estoque", value=int(item['quantidade']))
            
            col4, col5 = st.columns(2)
            e_amp = col4.number_input("Amperagem", value=int(item.get('amperagem', 60)))
            e_garantia = col5.number_input("Meses de Garantia", value=int(item.get('meses_garantia', 12)))

            col_btn1, col_btn2 = st.columns(2)
            if col_btn1.button("Salvar Alterações", use_container_width=True):
                novos_dados = {
                    "categoria": e_categoria.strip(),
                    "nome": e_nome.strip(),
                    "marca": e_marca.strip(),
                    "preco": e_preco,
                    "quantidade": e_qtd,
                    "amperagem": e_amp,
                    "meses_garantia": e_garantia
                }
                modal_confirmar_edicao_bateria(id_sel, novos_dados)
                
            if col_btn2.button("Excluir Bateria 🔴", use_container_width=True):
                modal_confirmar_exclusao_bateria(id_sel, e_nome)

# --- ABA 5: HISTÓRICO COM EDITAR VENDA ---
elif menu == "Histórico" and st.session_state["perfil"] == "ADM":
    st.header("Histórico de Vendas")
    res = supabase.table("vendas").select("*").order("id", desc=True).execute()
    df_hist = pd.DataFrame(res.data)
    
    if df_hist.empty:
        st.info("Nenhuma venda registrada no histórico.")
    else:
        for _, v in df_hist.iterrows():
            c1, c2, c3, c4, c5, c6, c7 = st.columns([1, 2, 2, 1.5, 1.2, 1.2, 1.2])
            c1.write(f"**#{v['id']}**")
            c2.write(f"**{v['cliente_nome']}**<br/>{v['produto_nome']}", unsafe_allow_html=True)
            c3.write(f"Data: {v['data_hora']}<br/>Placa: {v.get('veiculo_placa', 'N/A')}", unsafe_allow_html=True)
            
            forma_pgto_txt = v['forma_pagamento']
            if forma_pgto_txt == "Cartão de Crédito" and v.get('parcelas'):
                forma_pgto_txt += f" ({v['parcelas']})"

            c4.write(f"R$ {float(v['valor_total']):.2f}<br/>{forma_pgto_txt}", unsafe_allow_html=True)
            
            if c5.button("📄 PDF", key=f"pdf_{v['id']}"):
                modal_gerar_pdf(dict(v))
                
            if c6.button("✏ Edit", key=f"edit_v_{v['id']}"):
                modal_editar_venda(dict(v))

            if c7.button("🔴 Canc", key=f"canc_{v['id']}"):
                modal_confirmar_cancelamento_venda(v['id'], v['produto_nome'], int(v['quantidade']))
            st.divider()

# --- ABA 6: FECHAMENTO DE CAIXA DIÁRIO ---
elif menu == "Caixa Diário" and st.session_state["perfil"] == "ADM":
    st.header("Fechamento de Caixa Diário")
    data_filtro = st.date_input("Selecione a Data:", obter_agora_brasilia())
    data_str = data_filtro.strftime("%d/%m/%Y")

    res = supabase.table("vendas").select("*").execute()
    df_vendas_todas = pd.DataFrame(res.data)

    if not df_vendas_todas.empty:
        df_hoje = df_vendas_todas[df_vendas_todas['data_hora'].str.contains(data_str, na=False)]
    else:
        df_hoje = pd.DataFrame()

    if df_hoje.empty:
        st.warning(f"Nenhuma venda registrada no dia {data_str}.")
    else:
        total_dia = df_hoje['valor_total'].sum()
        qtd_vendas = len(df_hoje)

        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric("Faturamento do Dia", f"R$ {total_dia:.2f}")
        col_m2.metric("Total de Vendas", f"{qtd_vendas} vendas")
        col_m3.metric("Ticket Médio", f"R$ {(total_dia/qtd_vendas):.2f}" if qtd_vendas > 0 else "R$ 0.00")

        st.write("---")
        col_p1, col_p2 = st.columns(2)
        
        with col_p1:
            st.subheader("Vendas por Forma de Pagamento")
            df_pag = df_hoje.groupby("forma_pagamento")["valor_total"].sum().reset_index()
            df_pag.columns = ["Forma de Pagamento", "Total (R$)"]
            st.dataframe(df_pag, use_container_width=True, hide_index=True)

        with col_p2:
            st.subheader("Vendas por Vendedor")
            df_vend = df_hoje.groupby("vendedor")["valor_total"].sum().reset_index()
            df_vend.columns = ["Vendedor", "Total (R$)"]
            st.dataframe(df_vend, use_container_width=True, hide_index=True)

        st.write("---")
        st.subheader("Detalhamento das Vendas do Dia")
        
        df_exib_caixa = df_hoje.copy()
        df_exib_caixa['Forma Pagamento'] = df_exib_caixa.apply(
            lambda row: f"{row['forma_pagamento']} ({row['parcelas']})" if row['forma_pagamento'] == "Cartão de Crédito" and row.get('parcelas') else row['forma_pagamento'], axis=1
        )
        st.dataframe(df_exib_caixa[['id', 'data_hora', 'vendedor', 'cliente_nome', 'produto_nome', 'Forma Pagamento', 'valor_total']], use_container_width=True, hide_index=True)

        if REPORTLAB_DISPONIVEL:
            pdf_caixa = gerador_pdf_caixa(data_str, df_hoje, total_dia)
            st.download_button("📄 Baixar Relatório do Fechamento de Caixa (PDF)", data=pdf_caixa, file_name=f"fechamento_caixa_{data_str.replace('/', '_')}.pdf", mime="application/pdf", use_container_width=True)

# --- ABA 7: RELATÓRIO MENSAL (NOVA) ---
elif menu == "Relatório Mensal" and st.session_state["perfil"] == "ADM":
    st.header("📊 Relatório Mensal e Faturamento")
    
    res_todas = supabase.table("vendas").select("*").execute()
    df_todas = pd.DataFrame(res_todas.data)
    
    if df_todas.empty:
        st.warning("Nenhuma venda registrada no sistema ainda para gerar relatórios.")
    else:
        df_todas['Data_Convertida'] = pd.to_datetime(df_todas['data_hora'], format="%d/%m/%Y %H:%M:%S", errors='coerce')
        
        col_a, col_m = st.columns(2)
        meses_nomes = {1:"Janeiro", 2:"Fevereiro", 3:"Março", 4:"Abril", 5:"Maio", 6:"Junho", 7:"Julho", 8:"Agosto", 9:"Setembro", 10:"Outubro", 11:"Novembro", 12:"Dezembro"}
        
        ano_atual = obter_agora_brasilia().year
        mes_atual = obter_agora_brasilia().month
        
        anos_disponiveis = df_todas['Data_Convertida'].dt.year.dropna().astype(int).unique().tolist()
        if ano_atual not in anos_disponiveis:
            anos_disponiveis.append(ano_atual)
        anos_disponiveis.sort()
        
        ano_sel = col_a.selectbox("Selecione o Ano", anos_disponiveis, index=anos_disponiveis.index(ano_atual))
        opcoes_meses = [f"{k:02d} - {v}" for k, v in meses_nomes.items()]
        mes_sel_str = col_m.selectbox("Selecione o Mês", opcoes_meses, index=mes_atual-1)
        mes_sel = int(mes_sel_str.split(" ")[0])
        
        st.write("---")
        
        df_mes = df_todas[(df_todas['Data_Convertida'].dt.year == ano_sel) & (df_todas['Data_Convertida'].dt.month == mes_sel)]
        
        if df_mes.empty:
            st.info(f"Nenhuma venda registrada em {meses_nomes[mes_sel]} de {ano_sel}.")
            
            st.subheader(f"📅 Evolução de Vendas no Ano ({ano_sel})")
            df_ano = df_todas[df_todas['Data_Convertida'].dt.year == ano_sel]
            if not df_ano.empty:
                fat_ano = df_ano.groupby(df_ano['Data_Convertida'].dt.month)['valor_total'].sum().reset_index()
                fat_ano['Mês'] = fat_ano['Data_Convertida'].map(meses_nomes)
                fat_ano = fat_ano.set_index('Mês')
                st.bar_chart(fat_ano['valor_total'], color="#28a745")
                
        else:
            # 1. Indicadores Principais
            st.subheader("1. Indicadores Principais")
            total_fat = df_mes['valor_total'].sum()
            qtd_bat = df_mes['quantidade'].sum()
            ticket_medio = total_fat / len(df_mes)
            total_desc = df_mes['desconto'].sum()
            
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Faturamento Bruto", f"R$ {total_fat:.2f}")
            c2.metric("Baterias Vendidas", f"{qtd_bat} un")
            c3.metric("Ticket Médio", f"R$ {ticket_medio:.2f}")
            c4.metric("Descontos Concedidos", f"R$ {total_desc:.2f}")
            
            # 2. Relatório de Baterias (Top 3 e Tabela)
            st.write("---")
            st.subheader("2. Baterias Mais Vendidas")
            df_agrupado = df_mes.groupby("produto_nome").agg(
                Quantidade=("quantidade", "sum"), 
                Faturamento=("valor_total", "sum")
            ).reset_index().sort_values(by="Quantidade", ascending=False)
            
            st.markdown("**🏆 Top 3 Mais Vendidas no Mês (Atenção ao Estoque):**")
            top_3 = df_agrupado.head(3)
            cols_top = st.columns(3)
            for i, (idx, row) in enumerate(top_3.iterrows()):
                if i < 3:
                    cols_top[i].success(f"**{i+1}º {row['produto_nome']}**\n\nVendidas: {row['Quantidade']} un")
            
            st.write("")
            st.dataframe(df_agrupado, use_container_width=True, hide_index=True)
            
            # 3. Desmembramento Financeiro
            st.write("---")
            st.subheader("3. Desmembramento Financeiro e Equipe")
            colA, colB = st.columns(2)
            with colA:
                st.markdown("**Por Forma de Pagamento**")
                df_pag = df_mes.groupby("forma_pagamento")["valor_total"].sum().reset_index()
                df_pag.columns = ["Forma de Pagamento", "Total (R$)"]
                st.dataframe(df_pag, use_container_width=True, hide_index=True)
            with colB:
                st.markdown("**Por Vendedor**")
                df_vend = df_mes.groupby("vendedor")["valor_total"].sum().reset_index()
                df_vend.columns = ["Vendedor", "Total (R$)"]
                st.dataframe(df_vend, use_container_width=True, hide_index=True)
                
            # 4. Comparativo de Vendas no Ano
            st.write("---")
            st.subheader(f"4. Comparativo de Faturamento em {ano_sel}")
            df_ano = df_todas[df_todas['Data_Convertida'].dt.year == ano_sel]
            if not df_ano.empty:
                fat_ano = df_ano.groupby(df_ano['Data_Convertida'].dt.month)['valor_total'].sum().reset_index()
                fat_ano['Mês'] = fat_ano['Data_Convertida'].apply(lambda x: f"{x:02d} - {meses_nomes[x]}")
                fat_ano = fat_ano.set_index('Mês')
                st.bar_chart(fat_ano['valor_total'], color="#28a745")
                
            # 5. Exportação PDF
            st.write("---")
            st.subheader("5. Exportação")
            if REPORTLAB_DISPONIVEL:
                pdf_mensal = gerador_pdf_mensal(f"{meses_nomes[mes_sel]}/{ano_sel}", df_mes, total_fat, qtd_bat)
                st.download_button(
                    label=f"📄 Baixar Relatório de {meses_nomes[mes_sel]} (PDF)",
                    data=pdf_mensal,
                    file_name=f"relatorio_{meses_nomes[mes_sel]}_{ano_sel}.pdf".lower(),
                    mime="application/pdf",
                    use_container_width=True
                )

# --- ABA 8: PAINEL ADM ---
elif menu == "Painel ADM" and st.session_state["perfil"] == "ADM":
    st.header("Cadastrar Nova Bateria")
    
    lista_cats = obter_todas_categorias()
    
    col_cat, col_nome = st.columns(2)
    f_cat_sel = col_cat.selectbox("Categoria", lista_cats + ["+ Criar Nova Categoria"], key="cad_cat_sel")
    
    if f_cat_sel == "+ Criar Nova Categoria":
        f_cat = col_cat.text_input("Nome da Nova Categoria *", key="cad_cat_new")
    else:
        f_cat = f_cat_sel

    f_nome = col_nome.text_input("Nome do Modelo *", key="cad_nome")
    
    col1, col2, col3 = st.columns(3)
    f_amp = col1.number_input("Amperagem", value=60, key="cad_amp")
    f_marca = col2.text_input("Marca", value="Heliar", key="cad_marca")
    f_preco = col3.number_input("Preço (R$)", value=400.0, key="cad_preco")
    
    col4, col5 = st.columns(2)
    f_qtd = col4.number_input("Estoque Inicial", value=10, key="cad_qtd")
    f_garantia = col5.number_input("Meses de Garantia", value=12, key="cad_gar")
    
    st.write("")
    if st.button("Cadastrar Bateria ➕", use_container_width=True):
        if not f_cat.strip() or not f_nome.strip():
            st.error("Preencha Categoria e Nome do Modelo!")
        else:
            novo_prod = {
                "categoria": f_cat.strip(),
                "nome": f_nome.strip(),
                "amperagem": int(f_amp),
                "marca": f_marca.strip(),
                "preco": float(f_preco),
                "quantidade": int(f_qtd),
                "meses_garantia": int(f_garantia)
            }
            supabase.table("produtos").insert(novo_prod).execute()
            st.success(f"Bateria '{f_nome}' cadastrada na categoria '{f_cat}' com sucesso!")
            
            # Grava no log
            registrar_log(
                acao="Cadastro de Nova Bateria",
                detalhes=f"Cadastrou bateria '{f_nome}' na categoria '{f_cat}' (Preço: R$ {f_preco:.2f}, Estoque Inicial: {f_qtd})",
                nivel="INFO"
            )
            st.rerun()

# --- ABA EXCLUSIVA DE LOGS ---
elif menu == "Auditoria & Logs" and st.session_state["perfil"] == "LOGS":
    st.header("📋 Registro de Auditoria & Logs do Sistema")
    st.info("Acesso exclusivo para auditoria de ações realizadas pelos usuários.")
    
    try:
        res_logs = supabase.table("logs").select("*").order("id", desc=True).execute()
        df_logs = pd.DataFrame(res_logs.data)
        
        if df_logs.empty:
            st.warning("Nenhum registro de log encontrado até o momento.")
        else:
            for _, row in df_logs.iterrows():
                icone = "🔴" if row.get('nivel') == "PERIGO" else ("🟡" if row.get('nivel') == "AVISO" else "🔵")
                titulo_expander = f"{icone} [{row.get('data_hora')}] {row.get('usuario')} - {row.get('acao')}"
                
                with st.expander(titulo_expander):
                    st.write(f"**ID do Log:** #{row.get('id')}")
                    st.write(f"**Data e Hora:** {row.get('data_hora')}")
                    st.write(f"**Usuário Responsável:** {row.get('usuario')}")
                    st.write(f"**Ação Realizada:** {row.get('acao')}")
                    st.write(f"**Nível:** {row.get('nivel')}")
                    st.write(f"**Detalhes Completos:** {row.get('detalhes')}")
    except Exception as e:
        st.error(f"Erro ao carregar logs: {e}")
