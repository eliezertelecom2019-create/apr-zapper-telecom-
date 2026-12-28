# ==========================================
# TELA 2: ENTREGA DE MATERIAL EM LOTE (COM SENHA E CIDADE)
# ==========================================
else:
  st.title("📦 Saída de Estoque para Técnico")

  senha_digitada = st.text_input(
      "🔒 Digite a senha de administrador para liberar:", type="password"
  )

  if senha_digitada == st.secrets["senha_estoque"]:
    # Técnico e Cidade fora do form para nunca resetarem sozinhos
    col1, col2 = st.columns(2)
    with col1:
      tec_estoque = st.selectbox(
          "Técnico:*", ["Selecione..."] + LISTA_TECNICOS, key="sel_tec_est"
      )
    with col2:
      cid_estoque = st.selectbox(
          "Cidade:*", ["Selecione..."] + LISTA_CIDADES, key="sel_cid_est"
      )

    data_estoque = st.date_input(
        "Data da Entrega:*",
        value=datetime.now(),
        format="DD/MM/YYYY",
        key="data_est",
    )

    with st.form("form_estoque", clear_on_submit=True):
      st.subheader("Quantidade de Materiais Entregues")
      quantidades_estoque = {}
      for mat in LISTA_MATERIAIS:
        quantidades_estoque[mat] = st.number_input(
            mat, min_value=0, step=1, key=f"est_{mat}"
        )

      st.subheader("Equipamentos Entregues (ONU / Roteadores)")
      for eqp in LISTA_EQUIPAMENTOS:
        quantidades_estoque[eqp] = st.number_input(
            eqp, min_value=0, step=1, key=f"est_{eqp}"
        )

      salvar_estoque = st.form_submit_button(
          "📥 Registrar Entrega ao Técnico", use_container_width=True
      )

      if salvar_estoque:
        if tec_estoque == "Selecione..." or cid_estoque == "Selecione...":
          st.warning("⚠️ Selecione o Técnico e a Cidade!")
        else:
          linhas_para_salvar = []
          data_formatada = data_estoque.strftime("%d/%m/%Y")

          for item, qtd in quantidades_estoque.items():
            if qtd > 0:
              linhas_para_salvar.append(
                  [data_formatada, tec_estoque, cid_estoque, item, qtd]
              )

          if not linhas_para_salvar:
            st.warning(
                "⚠️ Informe a quantidade de pelo menos 1 item antes de salvar!"
            )
          else:
            try:
              aba_carga = conectar_planilha("Carga_Tecnicos")
              aba_carga.append_rows(linhas_para_salvar)
              st.success(
                  f"✅ {len(linhas_para_salvar)} item(ns) registrado(s) de uma vez para {tec_estoque} ({cid_estoque})!"
              )
              st.session_state["pdf_bytes"] = gerar_pdf_entrega(
                  tec_estoque, cid_estoque, data_formatada, linhas_para_salvar
              )
              st.session_state["pdf_nome"] = (
                  f"Saida_Estoque_{tec_estoque}_{data_estoque.strftime('%d-%m-%Y')}.pdf"
              )
            except Exception as erro:
              st.error(f"Erro ao registrar no estoque: {erro}")

    if "pdf_bytes" in st.session_state:
      st.download_button(
          label="📄 Baixar / Imprimir Comprovante (PDF)",
          data=st.session_state["pdf_bytes"],
          file_name=st.session_state["pdf_nome"],
          mime="application/pdf",
          use_container_width=True,
      )

  elif senha_digitada != "":
    st.error("❌ Senha incorreta! Acesso restrito ao administrador.")

