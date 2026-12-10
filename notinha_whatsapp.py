"""Envio assistido de comprovantes PDF, sem API do WhatsApp ou nuvem."""
import base64
import html
import hashlib
import json
import os
import time
from uuid import uuid4
import re
from urllib.parse import urlencode, urlsplit

import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client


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


BUCKET = "comprovantes-whatsapp"
VALIDADE = 24 * 60 * 60


def config(nome):
    if os.environ.get(nome):
        return os.environ[nome]
    try:
        return st.secrets.get(nome, "")
    except Exception:
        return ""


def gerar_link(pdf, supabase_url, supabase_key):
    # Cliente separado da conexão de vendas. Credenciais exclusivamente
    # no servidor, com permissões limitadas ao bucket privado.
    cliente = create_client(supabase_url, supabase_key)
    cliente.auth.sign_in_with_password({
        "email": config("NOTINHA_STORAGE_EMAIL"),
        "password": config("NOTINHA_STORAGE_PASSWORD"),
    })
    bucket = cliente.storage.get_bucket(BUCKET)
    publico = bucket.get("public") if isinstance(bucket, dict) else getattr(bucket, "public", None)
    if publico is not False:
        raise ValueError("Não foi possível confirmar bucket privado.")
    objetos = cliente.storage.from_(BUCKET)
    caminho = uuid4().hex + "/Power_Baterias_comprovante.pdf"
    objetos.upload(caminho, pdf, {"content-type": "application/pdf", "upsert": "false"})
    try:
        resposta = objetos.create_signed_url(caminho, VALIDADE, {"download": True})
        link = resposta.get("signedURL") or resposta.get("signedUrl")
        if not isinstance(link, str):
            raise ValueError("Link não retornado.")
        partes = urlsplit(link)
        if partes.scheme != "https" or partes.netloc != urlsplit(supabase_url).netloc or not partes.query:
            raise ValueError("Link inválido.")
        return link
    except Exception:
        try:
            objetos.remove([caminho])
        except Exception:
            pass
        raise


def painel_whatsapp(venda, pdf, nome, supabase_url, supabase_key):
    st.markdown("#### Enviar notinha")
    usuario = st.session_state.get("usuario_key", "")
    versao = hashlib.sha256(json.dumps(venda, sort_keys=True, default=str).encode()).hexdigest()[:20]
    prefixo = f"nota_rapida_{usuario}_{venda['id']}_{versao}"
    telefone = st.text_input("WhatsApp do cliente (com DDD)", key=prefixo + "_tel",
                             placeholder="(61) 99999-9999", max_chars=22)
    numero = normalizar_telefone(telefone)
    habilitado = (str(config("NOTINHA_LINK_HABILITADO")).lower() in ("true", "1")
                  and bool(config("NOTINHA_STORAGE_EMAIL"))
                  and bool(config("NOTINHA_STORAGE_PASSWORD")))
    if telefone and not numero:
        st.warning("Confira o número com DDD.")
    if habilitado:
        if numero:
            cache = st.session_state.get("_nota_link_atual")
            # Um único cache na sessão, vinculado ao usuário e aos dados
            # da venda; não gerar outro arquivo se o telefone mudar.
            if not cache or cache[0] != prefixo or cache[2] <= time.time() + 120:
                try:
                    with st.spinner("Preparando notinha..."):
                        link = gerar_link(pdf, supabase_url, supabase_key)
                    cache = (prefixo, link, time.time() + VALIDADE)
                    st.session_state["_nota_link_atual"] = cache
                except Exception:
                    cache = None
                    st.warning("Não foi possível preparar o link. Use a opção de PDF abaixo.")
            if cache:
                mensagem = ("Olá! A Power Baterias agradece pela preferência. 🔋\n\n"
                            "Seu comprovante de compra está pronto. Baixe e guarde o PDF "
                            "para futuras consultas de garantia:\n" + cache[1] +
                            "\n\nO link fica disponível por até 24 horas.")
                st.link_button("💬 Enviar notinha pelo WhatsApp", url_whatsapp(numero, mensagem),
                               use_container_width=True, type="primary")
                st.caption("Confira o número e a conta comercial antes de enviar. O link pode ser acessado por quem o receber.")
            else:
                st.link_button("Abrir conversa do cliente", url_whatsapp(numero, MENSAGEM),
                               use_container_width=True)
        else:
            st.button("💬 Enviar notinha pelo WhatsApp", disabled=True,
                      key=prefixo + "_disabled", use_container_width=True)
            st.caption("Digite o número com DDD e confirme o campo para preparar o PDF.")
    else:
        st.caption("Envio por link ainda não habilitado. Compartilhe o PDF ou baixe e anexe.")
        if numero:
            st.link_button("Abrir conversa do cliente", url_whatsapp(numero, MENSAGEM),
                           use_container_width=True)
    with st.expander("Outras opções do comprovante"):
        st.download_button("Baixar PDF", pdf, file_name=nome, mime="application/pdf",
                           key=prefixo + "_download", use_container_width=True, on_click="ignore")
        compartilhar_pdf(pdf, nome)
        st.caption("O compartilhamento do arquivo depende do aparelho; escolha o destinatário no WhatsApp.")
