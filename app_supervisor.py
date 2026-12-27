from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import streamlit as st

st.set_page_config(page_title="APR Supervisor - Zapper", page_icon="🛡️", layout="centered")

@st.cache_resource
def conectar_planilha():
    escopos = [
        "https://googleapis.com/auth/spreadsheets",
        "https://googleapis.com/auth/drive",
    ]
    credenciais = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=escopos
    )
    cliente = gspread.authorize(credenciais)
    return cliente.open(st.secrets["PLANILHA_NOME"]).worksheet("APR")

st.title("🛡️ Painel do Supervisor - APR")
st.caption("Zapper Telecom - Análise e Liberação Remota de Serviços")

supervisor_nome = st.text_input("Nome do Supervisor")
pin = st.text_input("PIN de Acesso", type="password")

if pin != "1234" or not supervisor_nome:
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
            data_hora, os_num, tec, local, clima, sinal, animais, alt, sub, link_foto, status, _ = (
                dados + [""] * 12
            )[:12]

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

                col1, col2 = st.columns(2)
                with col1:
                    if st.button("✅ LIBERAR SERVIÇO", key=f"lib_{num_linha}", type="primary", use_container_width=True):
                        hora_decisao = datetime.now().strftime("%H:%M")
                        aba_apr.update_cell(num_linha, 11, "LIBERADO")
                        aba_apr.update_cell(num_linha, 12, f"Liberado por {supervisor_nome} às {hora_decisao}. {obs}")
                        st.success(f"OS {os_num} LIBERADA!")
                        st.rerun()

                with col2:
                    if st.button("⛔ NEGAR / BLOQUEAR", key=f"neg_{num_linha}", use_container_width=True):
                        hora_decisao = datetime.now().strftime("%H:%M")
                        aba_apr.update_cell(num_linha, 11, "NEGADO")
                        aba_apr.update_cell(num_linha, 12, f"Negado por {supervisor_nome} às {hora_decisao}. {obs}")
                        st.error(f"OS {os_num} NEGADA!")
                        st.rerun()

except Exception as e:
    st.error(f"Erro ao carregar planilha: {e}")
