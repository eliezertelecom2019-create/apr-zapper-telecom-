from datetime import datetime
import streamlit as st

st.set_page_config(page_title="APR Telecom", page_icon="📡", layout="centered")

st.title("📡 APR Digital - Telecomunicações")
st.caption("Análise Preliminar de Risco para Instalação e Manutenção de Campo.")

# --- 1. IDENTIFICAÇÃO ---
st.header("1. Dados da Ordem de Serviço")
tecnico = st.text_input("Nome do Técnico")
os_numero = st.text_input("Número da OS / Chamado")
local = st.text_input("Endereço / Poste / CTO")

# --- 2. CONDIÇÕES GERAIS E CLIMA ---
st.header("2. Condições Ambientais e Via Pública")

clima = st.radio(
    "Há chuva, ventos fortes ou raios na região?",
    ["Não", "Sim"],
    horizontal=True,
)
sinalizacao = st.radio(
    "Via sinalizada com cones/fitas e técnico usando colete refletivo?",
    ["Sim", "Não"],
    horizontal=True,
)
animais = st.radio(
    "Foi feita inspeção visual contra insetos/animais peçonhentos (vespas, aranhas)?",
    ["Sim", "Não"],
    horizontal=True,
)

# --- 3. RISCOS ESPECÍFICOS (PERGUNTAS DINÂMICAS) ---
st.header("3. Escopo da Atividade")

trabalho_altura = st.checkbox("Haverá subida em poste, escada ou telhado (NR-35)?")
caixa_subterranea = st.checkbox("Haverá abertura de caixa subterrânea (NR-33)?")

# Variáveis de controle para travas
poste_ok = "N/A"
tensao_ok = "N/A"
cinto_ok = "N/A"
caixa_ok = "N/A"

if trabalho_altura:
    st.subheader("📋 Checklist de Altura e Rede Aérea")
    poste_ok = st.radio(
        "Poste inspecionado (sem podridão, rachaduras ou inclinação)?",
        ["Sim", "Não"],
        horizontal=True,
    )
    tensao_ok = st.radio(
        "Realizado teste de ausência de tensão no cabo mensageiro/ferragens (NR-10)?",
        ["Sim", "Não"],
        horizontal=True,
    )
    cinto_ok = st.radio(
        "Escada amarrada no topo e cinto paraquedista ancorado?",
        ["Sim", "Não"],
        horizontal=True,
    )

if caixa_subterranea:
    st.subheader("📋 Checklist de Caixa Subterrânea")
    caixa_ok = st.radio(
        "Caixa ventilada, sem acúmulo de água/gases e cabos íntegros?",
        ["Sim", "Não"],
        horizontal=True,
    )

# --- 4. EVIDÊNCIA FOTOGRÁFICA ---
st.header("4. Registro Fotográfico")
foto = st.camera_input("Tire uma foto do local já sinalizado (opcional/recomendado)")

# --- LÓGICA DE TRAVAS DE SEGURANÇA ---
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

# --- 5. LIBERAÇÃO DO SUPERVISOR ---
st.header("5. Autorização do Supervisor")

if motivos_bloqueio:
    st.error("🚨 **SERVIÇO BLOQUEADO AUTOMATICAMENTE!**")
    for motivo in motivos_bloqueio:
        st.write(f"- ❌ {motivo}")
    st.info("Corrija as pendências acima para habilitar a liberação do supervisor.")
else:
    supervisor = st.text_input("Nome do Supervisor")
    pin = st.text_input("PIN de Autorização", type="password")
    decisao = st.radio("Parecer Final:", ["LIBERADO", "NEGADO"], horizontal=True)

    if st.button("Finalizar e Salvar APR", use_container_width=True):
        if not tecnico or not os_numero or not supervisor:
            st.warning("Preencha o Técnico, a OS e o Supervisor.")
        elif pin != "1234":
            st.error("❌ PIN incorreto.")
        else:
            agora = datetime.now()
            data_str = agora.strftime("%d/%m/%Y %H:%M")
            timestamp = agora.strftime("%Y%m%d_%H%M")
            
            # Salvar a foto se o técnico tirou uma
            status_foto = "Não anexada"
            if foto is not None:
                nome_foto = f"FOTO_OS_{os_numero}_{timestamp}.jpg"
                with open(nome_foto, "wb") as img_file:
                    img_file.write(foto.getbuffer())
                status_foto = f"Salva em {nome_foto}"

            # Salvar o relatório TXT
            nome_arquivo = f"APR_OS_{os_numero}_{timestamp}.txt"
            with open(nome_arquivo, "w", encoding="utf-8") as f:
                f.write(f"=== APR TELECOM - STATUS: {decisao} ===\n")
                f.write(f"Data/Hora: {data_str} | OS: {os_numero}\n")
                f.write(f"Tecnico: {tecnico} | Supervisor: {supervisor}\n")
                f.write(f"Local: {local}\n")
                f.write(f"Evidencia Fotografica: {status_foto}\n\n")
                f.write("--- CHECKLIST ---\n")
                f.write(f"Chuva/Vento/Raios: {clima}\n")
                f.write(f"Sinalizacao e Colete: {sinalizacao}\n")
                f.write(f"Inspecao Animais/Insetos: {animais}\n")
                if trabalho_altura:
                    f.write(f"[ALTURA] Poste OK: {poste_ok} | Teste Tensao: {tensao_ok} | Escada/Cinto: {cinto_ok}\n")
                if caixa_subterranea:
                    f.write(f"[SUBTERRANEA] Condicoes OK: {caixa_ok}\n")

            if decisao == "LIBERADO":
                st.success(f"✅ OS {os_numero} LIBERADA! Arquivo `{nome_arquivo}` gerado.")
            else:
                st.error(f"⛔ OS {os_numero} NEGADA! Registro salvo em `{nome_arquivo}`.")
