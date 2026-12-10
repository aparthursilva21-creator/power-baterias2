"""Compartilhamento de comprovantes sem API do WhatsApp."""
import base64
import html
import hashlib
import json
import os
import re
import time
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client

BUCKET = "comprovantes-whatsapp"
VALIDADE_SEGUNDOS = 24 * 60 * 60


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


def configuracao(nome):
    valor = os.environ.get(nome)
    if valor:
        return valor
    try:
        return st.secrets.get(nome, "")
    except Exception:
        return ""


def criar_link_privado(pdf, nome, url, chave, email, senha):
    # Cliente isolado e usuário técnico restrito ao bucket. Nunca usar o
    # cliente global de vendas nem colocar credenciais no navegador.
    cliente = create_client(url, chave)
    cliente.auth.sign_in_with_password({"email": email, "password": senha})
    bucket = cliente.storage.get_bucket(BUCKET)
    publico = bucket.get("public") if isinstance(bucket, dict) else getattr(bucket, "public", None)
    if publico is not False:
        raise ValueError("Bucket privado não confirmado")
    caminho = f"{uuid4().hex}/{nome}"
    arquivos = cliente.storage.from_(BUCKET)
    arquivos.upload(caminho, pdf, {"content-type": "application/pdf", "upsert": "false"})
    try:
        resposta = arquivos.create_signed_url(caminho, VALIDADE_SEGUNDOS)
        link = resposta.get("signedURL") or resposta.get("signedUrl")
        if not isinstance(link, str):
            raise ValueError("Link indisponível")
        destino = urlsplit(link)
        if destino.scheme != "https" or destino.netloc != urlsplit(url).netloc:
            raise ValueError("Destino inválido")
        return link
    except Exception:
        try:
            arquivos.remove([caminho])
        except Exception:
            pass
        raise


def compartilhar_pdf(pdf, nome):
    # A API nativa é opcional: alguns navegadores/iframes não a permitem.
    # Não publica o arquivo em nenhum servidor externo.
    dados = base64.b64encode(pdf).decode("ascii")
    nome = html.escape(nome, quote=True)
    components.html(f"""
    <button id="share" type="button" style="width:100%;padding:10px;border:1px solid #28a745;border-radius:8px;background:#168b49;color:white;font:600 15px Arial;cursor:pointer" data-name="{nome}">Compartilhar PDF pelo aparelho</button>
    <div id="status" role="status" style="font:13px Arial;color:#808080;margin-top:5px"></div>
    <script>
    const botao = document.getElementById('share');
    const status = document.getElementById('status');
    const arquivo = new File([Uint8Array.from(atob('{dados}'), c => c.charCodeAt(0))], botao.dataset.name, {{type:'application/pdf'}});
    if (!navigator.share || !navigator.canShare || !navigator.canShare({{files:[arquivo]}})) {{
        botao.disabled = true;
        botao.style.opacity = '.6';
        status.textContent = 'Compartilhamento direto indisponível. Use Baixar comprovante.';
    }}
    botao.addEventListener('click', async () => {{
        try {{
            await navigator.share({{files:[arquivo]}});
            status.textContent = 'Compartilhamento aberto no aparelho.';
        }} catch (e) {{
            status.textContent = e.name === 'AbortError' ? 'Compartilhamento cancelado.' : 'Não foi possível compartilhar. Baixe o PDF e anexe no WhatsApp.';
        }}
    }});
    </script>
    """, height=86)


def painel_whatsapp(venda, pdf, nome, supabase_url, supabase_key):
    st.markdown("#### Enviar pelo WhatsApp")
    st.caption("Use o WhatsApp Business da loja conectado a este aparelho. Confira a conta e o destinatário antes de enviar.")
    usuario = st.session_state.get("usuario_key", "")
    versao = hashlib.sha256(json.dumps(venda, sort_keys=True, default=str).encode()).hexdigest()[:16]
    prefixo = f"nota_whatsapp_{usuario}_{venda['id']}_{versao}"
    telefone = st.text_input("WhatsApp do cliente (com DDD)", key=prefixo + "_tel", placeholder="(61) 99999-9999", max_chars=22)
    numero = normalizar_telefone(telefone)
    if telefone and not numero:
        st.warning("Informe um telefone brasileiro válido, com DDD.")
    email = configuracao("NOTINHA_STORAGE_EMAIL")
    senha = configuracao("NOTINHA_STORAGE_PASSWORD")
    link = None
    if email and senha:
        if st.button("Preparar notinha para o WhatsApp", key=prefixo + "_gerar", disabled=not numero, use_container_width=True):
            st.session_state.pop(prefixo + "_link", None)
            try:
                with st.spinner("Preparando comprovante privado..."):
                    link = criar_link_privado(pdf, nome, supabase_url, supabase_key, email, senha)
                st.session_state[prefixo + "_link"] = (numero, link, time.time() + VALIDADE_SEGUNDOS)
            except Exception:
                st.error("Não foi possível preparar o link privado. Use o PDF ou tente novamente.")
        salvo = st.session_state.get(prefixo + "_link")
        if salvo and salvo[0] == numero and salvo[2] > time.time():
            link = salvo[1]
    else:
        st.caption("Link do PDF ainda não configurado. Você pode compartilhar o arquivo pelo aparelho ou baixar e anexar.")
    if numero:
        if link:
            mensagem = ("Olá! A Power Baterias agradece pela preferência. 🔋\n"
                        "Seu comprovante de compra está disponível no link abaixo por 24 horas. "
                        "Baixe e guarde o PDF para futuras consultas de garantia.\n\n" + link)
            st.link_button("Abrir WhatsApp com a notinha", url_whatsapp(numero, mensagem), use_container_width=True)
            st.caption("O link permite acesso a quem o receber. Envie apenas ao cliente correto.")
        else:
            mensagem = "Olá! A Power Baterias agradece pela preferência. 🔋 Vou enviar seu comprovante de compra nesta conversa."
            st.link_button("Abrir conversa no WhatsApp (sem PDF)", url_whatsapp(numero, mensagem), use_container_width=True)
    compartilhar_pdf(pdf, nome)
    st.caption("O sistema não envia mensagens sozinho nem confirma a entrega.")
