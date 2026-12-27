import base64
from datetime import datetime
from zoneinfo import ZoneInfo

import io
import gspread
from PIL import Image
import requests
import streamlit as st
from streamlit_drawable_canvas import st_canvas

st.set_page_config(page_title="APR Supervisor - Zapper", page_icon="🛡️", layout="centered")

@st.cache_resource
def conectar_planilha():
    cliente = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
    return cliente.open(st.secrets["PLANILHA_NOME"]).worksheet("APR")

def upload_assinatura_imgbb(image_data):
    imagem = Image.fromarray(image_data.astype("uint8"), "RGBA")
    fundo_branco = Image.new("RGBA", imagem.size, "WHITE")
    fundo_branco.paste(imagem, (0, 0), imagem)
    buffer = io.BytesIO()
    fundo_branco.convert("RGB").save(buffer, format="PNG")

    url = "https://api." + "imgbb.com" + "/1/upload"
    payload = {
        "key": st.secrets["IMGBB_API_KEY"],
        "image": base64.b64encode(buffer.getvalue()).decode("utf-8"),
    }
    resposta = requests.post(url, data=payload, timeout=15)
    if resposta.status_code == 200:
        return resposta.json()["data"]["url"]
    return "Erro ao salvar assinatura"

st.title("🛡️ Painel do Supervisor - APR")
st.caption("Zapper Telecom - Análise e Liberação Remota de Serviços")

supervisor_nome = st.text_input("Nome do Supervisor")
pin = st.text_input("PIN de Acesso", type="password")

if pin != "ZapperAPR" or not supervisor_nome:
    st.info("Digite seu nome e o PIN do supervisor para visualizar as APRs pendentes.")
    st.stop()

if st.button("🔄 Atualizar Lista de Solicitações", use_container_width=True):
    st.rerun()

try:
    aba_apr = conectar_planilha()
    todas_linhas = aba_apr.get_all_values()

    if len(todas_linhas) <= 1:
        st.info("Nenhuma APR registrada ainda.")
    else:
        pendentes = []
        for idx, linha in enumerate(todas_linhas[1:], start=2):
            if len(linha) >= 11 and linha[10] == "AGUARDANDO SUPERVISOR":
                pendentes.append((idx, linha))

        st.subheader(f"⏳ Solicitações Aguardando Liberação: {len(pendentes)}")

        if not pendentes:
            st.success("Nenhuma APR pendente no momento!")

        for num_linha, dados in pendentes:
            data_hora, os_num, tec, local, clima, sinal, animais, alt, sub, link_foto, status, _, _ = (
                dados + [""] * 13
            )[:13]

            with st.container(border=True):
                st.markdown(f"### 📋 OS: `{os_num}` — Técnico: **{tec}**")
                st.write(f"📅 **Data/Hora:** {data_hora} | 📍 **Local:** {local}")
                st.write(f"🌦️ **Chuva/Vento:** {clima} | 🚧 **Sinalização:** {sinal} | 🕷️ **Animais:** {animais}")
                st.write(f"🪜 **Altura (NR-35/10):** {alt}")
                st.write(f"🕳️ **Subterrânea (NR-33):** {sub}")

                if link_foto and link_foto.startswith("http"):
                    st.image(link_foto, caption=f"Evidência enviada por {tec}", use_container_width=True)
                else:
                    st.warning("Foto não disponível ou link inválido.")

                obs = st.text_input("Observação / Recomendação (opcional)", key=f"obs_{num_linha}")

                st.write("✍️ **Assinatura do Supervisor (desenhe no quadro abaixo):**")
                canvas_assinatura = st_canvas(
                    fill_color="rgba(255, 255, 255, 0)",
                    stroke_width=3,
                    stroke_color="#000000",
                    background_color="#F8F9FA",
                    height=140,
                    width=320,
                    drawing_mode="freedraw",
                    return_image_data=True,

                    key=f"assinatura_{num_linha}",
                )

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ LIBERAR SERVIÇO", key=f"lib_{num_linha}", type="primary", use_container_width=True):
                        if canvas_assinatura.image_data is None or canvas_assinatura.image_data[:, :, 3].max() == 0:
                            st.warning("⚠️ Assine no quadro acima antes de liberar.")
                        else:
                            with st.spinner("Salvando assinatura e liberando OS..."):
                                link_ass = upload_assinatura_imgbb(canvas_assinatura.image_data)
                                hora_decisao = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%H:%M")

                                aba_apr.update_cell(num_linha, 11, "LIBERADO")
                                aba_apr.update_cell(num_linha, 12, f"Liberado por {supervisor_nome} às {hora_decisao}. {obs}")
                                aba_apr.update_cell(num_linha, 13, link_ass)
                                st.success(f"OS {os_num} LIBERADA!")
                                st.rerun()

                with col2:
                    if st.button("⛔ NEGAR / BLOQUEAR", key=f"neg_{num_linha}", use_container_width=True):
                        if canvas_assinatura.image_data is None or canvas_assinatura.image_data[:, :, 3].max() == 0:
                            st.warning("⚠️ Assine no quadro acima antes de registrar o parecer.")
                        else:
                            with st.spinner("Salvando assinatura e bloqueando OS..."):
                                link_ass = upload_assinatura_imgbb(canvas_assinatura.image_data)
                                 hora_decisao = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%H:%M")

                                aba_apr.update_cell(num_linha, 11, "NEGADO")
                                aba_apr.update_cell(num_linha, 12, f"Negado por {supervisor_nome} às {hora_decisao}. {obs}")
                                aba_apr.update_cell(num_linha, 13, link_ass)
                                st.error(f"OS {os_num} NEGADA!")
                                st.rerun()

except Exception as e:
    st.error(f"Erro ao carregar planilha: {e}")
