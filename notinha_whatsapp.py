"""Envio assistido de comprovantes PDF, sem API do WhatsApp ou nuvem."""
import base64
import html
import re
from urllib.parse import urlencode

import streamlit as st
import streamlit.components.v1 as components


MENSAGEM = ("Olá! A Power Baterias agradece pela preferência. 🔋 "
            "Segue o comprovante da sua compra. Guarde-o para futuras consultas de garantia.")


def normalizar_telefone(valor):
    valor = valor.strip()
    if not re.fullmatch(r"[+\d()\s.-]+", valor):
        return None
    numero = re.sub(r"\D", "", valor)
    if len(numero) in (12, 13) and numero.startswith("55"):
        numero = numero[2:]
    if not re.fullmatch(r"[1-9]\d(?:9\d{8}|[2-5]\d{7})", numero):
        return None
    return "55" + numero


def url_whatsapp(numero, mensagem):
    return "https://wa.me/" + numero + "?" + urlencode({"text": mensagem})


def compartilhar_pdf(pdf, nome):
    # O PDF fica na sessão atual: sem upload, sem URL pública.
    dados = base64.b64encode(pdf).decode("ascii")
    nome = html.escape(nome, quote=True)
    mensagem = html.escape(MENSAGEM, quote=True)
    components.html(f"""
    <button id="share" type="button"
        style="width:100%;padding:12px;border:0;border-radius:8px;background:#168b49;color:white;font:600 15px Arial;cursor:pointer"
        data-name="{nome}" data-message="{mensagem}">Compartilhar notinha em PDF</button>
    <div id="status" role="status" style="font:13px Arial;color:#888;margin-top:6px"></div>
    <script>
    const botao = document.getElementById('share');
    const status = document.getElementById('status');
    const arquivo = new File([Uint8Array.from(atob('{dados}'), c => c.charCodeAt(0))], botao.dataset.name, {{type:'application/pdf'}});
    const soArquivo = {{files:[arquivo]}};
    const comMensagem = {{files:[arquivo], text:botao.dataset.message}};
    function suporta(dados) {{
        try {{ return !!navigator.share && !!navigator.canShare && navigator.canShare(dados); }}
        catch(e) {{ return false; }}
    }}
    if (!suporta(soArquivo)) {{
        botao.disabled = true;
        botao.style.opacity = '.55';
        status.textContent = 'Compartilhamento indisponível neste navegador. Use a opção de baixar PDF.';
    }}
    botao.addEventListener('click', async () => {{
        botao.disabled = true;
        try {{
            await navigator.share(suporta(comMensagem) ? comMensagem : soArquivo);
            status.textContent = 'Arquivo compartilhado com o aplicativo escolhido. Confira o envio no WhatsApp.';
        }} catch (e) {{
            status.textContent = e.name === 'AbortError' ? 'Compartilhamento cancelado.' : 'Não foi possível compartilhar. Baixe o PDF e anexe no WhatsApp.';
        }} finally {{
            botao.disabled = false;
        }}
    }});
    </script>
    """, height=100)


def painel_whatsapp(venda, pdf, nome):
    st.markdown("#### Enviar comprovante pelo WhatsApp")
    st.caption("Confira se o WhatsApp Business ativo é o da loja que você utiliza.")
    st.markdown("**No celular — compartilhar o PDF**")
    st.caption("Toque abaixo, escolha WhatsApp Business e selecione o cliente. O arquivo vai junto; o aplicativo pode ou não aceitar o texto junto ao documento.")
    compartilhar_pdf(pdf, nome)
    st.markdown("**No computador — abrir a conversa do cliente**")
    usuario = st.session_state.get("usuario_key", "")
    prefixo = f"nota_whatsapp_{usuario}_{venda['id']}"
    telefone = st.text_input("WhatsApp do cliente (com DDD)", key=prefixo + "_tel", placeholder="(61) 99999-9999", max_chars=22)
    numero = normalizar_telefone(telefone)
    if telefone and not numero:
        st.warning("Informe um telefone brasileiro válido, com DDD.")
    if numero:
        st.link_button("Abrir WhatsApp com mensagem pronta", url_whatsapp(numero, MENSAGEM), use_container_width=True)
    st.caption("Baixe o PDF acima, abra a conversa e anexe o arquivo antes de enviar. Essa opção também funciona no celular caso o compartilhamento direto esteja indisponível.")
    st.caption("O sistema não confirma o envio nem escolhe a conta do WhatsApp automaticamente.")
