import base64
from datetime import datetime
from zoneinfo import ZoneInfo

import gspread
import requests
import streamlit as st

st.set_page_config(page_title="APR Técnico - Zapper", page_icon="📡", layout="centered")

@st.cache_resource
def conectar_planilha():
    cliente = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
    return cliente.open(st.secrets["PLANILHA_NOME"]).worksheet("APR")

def upload_foto_imgbb(foto_bytes):
    url = "https://api." + "imgbb.com" + "/1/upload"
    payload = {
        "key": st.secrets["IMGBB_API_KEY"],
        "image": base64.b64encode(foto_bytes).decode("utf-8"),
    }
    resposta = requests.post(url, data=payload, timeout=15)
    if resposta.status_code == 200:
        return resposta.json()["data"]["url"]
    return "Erro ao enviar foto"

st.title("📡 APR Digital - Campo (Técnico)")
st.caption("Zapper Telecom - Preencha antes de iniciar a atividade.")

aba_enviar, aba_consultar = st.tabs(["📝 Enviar Nova APR", "🔍 Consultar Liberação"])

with aba_enviar:
    st.header("1. Dados da Ordem de Serviço")
    tecnico = st.text_input("Nome do Técnico")
    os_numero = st.text_input("Número da OS / Chamado")
    local = st.text_input("Endereço / Poste / CTO")

    st.header("2. Condições Ambientais e Via Pública")
    clima = st.radio("Há chuva, ventos fortes ou raios na região?", ["Não", "Sim"], horizontal=True)
    sinalizacao = st.radio("Via sinalizada com cones/fitas e técnico usando colete refletivo?", ["Sim", "Não"], horizontal=True)
    animais = st.radio("Foi feita inspeção visual contra insetos/animais peçonhentos (vespas, aranhas)?", ["Sim", "Não"], horizontal=True)

    st.header("3. Escopo da Atividade")
    trabalho_altura = st.checkbox("Haverá subida em poste, escada ou telhado (NR-35)?")
    caixa_subterranea = st.checkbox("Haverá abertura de caixa subterrânea (NR-33)?")

    poste_ok = tensao_ok = cinto_ok = caixa_ok = "N/A"

    if trabalho_altura:
        st.subheader("📋 Checklist de Altura e Rede Aérea")
        poste_ok = st.radio("Poste inspecionado (sem podridão, rachaduras ou inclinação)?", ["Sim", "Não"], horizontal=True)
        tensao_ok = st.radio("Realizado teste de ausência de tensão no cabo mensageiro/ferragens (NR-10)?", ["Sim", "Não"], horizontal=True)
        cinto_ok = st.radio("Escada amarrada no topo e cinto paraquedista ancorado?", ["Sim", "Não"], horizontal=True)

    if caixa_subterranea:
        st.subheader("📋 Checklist de Caixa Subterrânea")
        caixa_ok = st.radio("Caixa ventilada, sem acúmulo de água/gases e cabos íntegros?", ["Sim", "Não"], horizontal=True)

    st.header("4. Registro Fotográfico")
    foto = st.camera_input("Tire uma foto do local já sinalizado e dos EPIs")

    motivos_bloqueio = []
    if clima == "Sim":
        motivos_bloqueio.append("Condição climática adversa (chuva/vento/raios).")
    if sinalizacao == "Não":
        motivos_bloqueio.append("Falta de sinalização viária ou colete refletivo.")
    if animais == "Não":
        motivos_bloqueio.append("Inspeção de animais/insetos não realizada.")
    if trabalho_altura:
        if poste_ok == "Não":
            motivos_bloqueio.append("Poste condenado ou sem inspeção.")
        if tensao_ok == "Não":
            motivos_bloqueio.append("Teste de tensão não realizado (Risco de choque).")
        if cinto_ok == "Não":
            motivos_bloqueio.append("Escada não amarrada ou sem cinto de segurança.")
    if caixa_subterranea and caixa_ok == "Não":
        motivos_bloqueio.append("Caixa subterrânea alagada ou sem condições seguras.")

    st.divider()

    if motivos_bloqueio:
        st.error("🚨 **SERVIÇO BLOQUEADO AUTOMATICAMENTE!**")
        for motivo in motivos_bloqueio:
            st.write(f"- ❌ {motivo}")
        st.info("Corrija as pendências acima para enviar a APR ao supervisor.")
    else:
        if st.button("📤 Enviar APR para o Supervisor", type="primary", use_container_width=True):
            if not tecnico or not os_numero or not local:
                st.warning("Preencha o Técnico, a OS e o Local.")
            elif foto is None:
                st.warning("Tire a foto do local sinalizado antes de enviar.")
            else:
                with st.spinner("Enviando foto e dados para o supervisor..."):
                    try:
                        link_foto = upload_foto_imgbb(foto.getvalue())
                        aba_apr = conectar_planilha()
                        data_str = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M")


                        detalhes_altura = (
                            f"Poste: {poste_ok} | Tensão: {tensao_ok} | Cinto/Escada: {cinto_ok}"
                            if trabalho_altura else "Não se aplica"
                        )
                        detalhes_sub = (
                            f"Caixa OK: {caixa_ok}" if caixa_subterranea else "Não se aplica"
                        )

                        nova_linha = [
                            data_str,
                            os_numero.strip(),
                            tecnico.strip(),
                            local.strip(),
                            clima,
                            sinalizacao,
                            animais,
                            detalhes_altura,
                            detalhes_sub,
                            link_foto,
                            "AGUARDANDO SUPERVISOR",
                            "",
                            "",
                        ]
                        aba_apr.append_row(nova_linha)
                        st.success(f"✅ APR da OS **{os_numero}** enviada! Aguarde a liberação na aba 'Consultar Liberação'.")
                    except Exception as e:
                        st.error(f"Erro ao enviar APR: {e}")

with aba_consultar:
   with aba_consultar:
    st.subheader("Verificar Status da OS")
    os_busca = st.text_input("Digite o número da sua OS")
    if st.button("🔄 Atualizar Status"):
        try:
            aba_apr = conectar_planilha()
            registros = aba_apr.get_all_records()
            encontrados = [r for r in registros if str(r.get("OS", "")).strip() == os_busca.strip()]
            if not encontrados:
                st.info("Nenhuma APR encontrada para essa OS.")
            else:
                ultimo = encontrados[-1]
                status = ultimo.get("STATUS", "")
                obs_sup = ultimo.get("SUPEVISOR_OBS", "")
                link_ass = str(ultimo.get("assinatura_supevisor", "")).strip()
                link_foto = str(ultimo.get("FOTO_URL", "")).strip()

                if status == "LIBERADO":
                    st.success(f"✅ **SERVIÇO LIBERADO!** ({obs_sup})")
                    if link_ass.startswith("http"):
                        st.image(link_ass, caption="✍️ Assinatura Digital do Supervisor", width=280)

                    comprovante_html = f"""
                    <html>
                    <head><meta charset="utf-8"><title>APR - OS {os_busca}</title></head>
                    <body style="font-family: Arial, sans-serif; max-width: 650px; margin: 20px auto; padding: 20px; border: 1px solid #ccc;">
                        <h2 style="color: #0b5394; text-align: center;">COMPROVANTE DE APR - ZAPPER TELECOM</h2>
                        <hr>
                        <p><strong>OS / Chamado:</strong> {ultimo.get('OS', '')}</p>
                        <p><strong>Data / Hora de Envio:</strong> {ultimo.get('DATA_HORA', '')}</p>
                        <p><strong>Técnico Responsável:</strong> {ultimo.get('TECNICO', '')}</p>
                        <p><strong>Local / Endereço:</strong> {ultimo.get('LOCAL', '')}</p>
                        <hr>
                        <h3>Checklist de Segurança</h3>
                        <ul>
                            <li><strong>Chuva / Ventos / Raios:</strong> {ultimo.get('CLIMA', '')}</li>
                            <li><strong>Sinalização Viária e Colete:</strong> {ultimo.get('SINALIZACAO', '')}</li>
                            <li><strong>Inspeção de Animais Peçonhentos:</strong> {ultimo.get('ANIMAIS', '')}</li>
                            <li><strong>Trabalho em Altura (NR-35/10):</strong> {ultimo.get('ALTURA_NR35', '')}</li>
                            <li><strong>Caixa Subterrânea (NR-33):</strong> {ultimo.get('SUBTERRANEA_NR33', '')}</li>
                        </ul>
                        <hr>
                        <h3>Parecer do Supervisor</h3>
                        <p><strong>Status:</strong> <span style="color: green; font-weight: bold;">{status}</span></p>
                        <p><strong>Liberação / Observação:</strong> {obs_sup}</p>
                        <p><strong>Assinatura Digital:</strong></p>
                        <img src="{link_ass}" style="max-width: 260px; border: 1px solid #eee; padding: 5px;">
                        <p><strong>Registro Fotográfico do Local:</strong></p>
                        <img src="{link_foto}" style="max-width: 100%; border: 1px solid #eee; padding: 5px;">
                    </body>
                    </html>
                    """

                    st.download_button(
                        label="📥 Baixar Comprovante da APR",
                        data=comprovante_html.encode("utf-8"),
                        file_name=f"APR_OS_{os_busca.strip()}.html",
                        mime="text/html",
                        use_container_width=True,
                    )

                elif status == "NEGADO":
                    st.error(f"⛔ **SERVIÇO NEGADO!** Motivo: {obs_sup}")
                    if link_ass.startswith("http"):
                        st.image(link_ass, caption="✍️ Assinatura Digital do Supervisor", width=280)
                else:
                    st.warning("⏳ **AGUARDANDO ANÁLISE DO SUPERVISOR...** Clique em atualizar novamente em instantes.")
        except Exception as e:
            st.error(f"Erro ao consultar: {e}")
