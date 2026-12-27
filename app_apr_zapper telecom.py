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

                if status == "LIBERADO":
                    st.success(f"✅ **SERVIÇO LIBERADO!** ({obs_sup})")
                    if link_ass.startswith("http"):
                        st.image(link_ass, caption="✍️ Assinatura Digital do Supervisor", width=280)
                elif status == "NEGADO":
                    st.error(f"⛔ **SERVIÇO NEGADO!** Motivo: {obs_sup}")
                    if link_ass.startswith("http"):
                        st.image(link_ass, caption="✍️ Assinatura Digital do Supervisor", width=280)
                else:
                    st.warning("⏳ **AGUARDANDO ANÁLISE DO SUPERVISOR...** Clique em atualizar novamente em instantes.")
        except Exception as e:
            st.error(f"Erro ao consultar: {e}")
