from io import BytesIO
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from app import Concurso, CatalogoConcursos, create_app


class CatalogoConcursosTests(unittest.TestCase):
    def setUp(self):
        self.catalogo = CatalogoConcursos(
            [
                Concurso("Prefeitura de Aurora", "Aurora", "PR", "Agente Administrativo", "Inscrições abertas", 39.90),
                Concurso("Câmara de Horizonte", "Horizonte", "SC", "Técnico Legislativo", "Edital publicado", 44.90),
            ]
        )

    def tearDown(self):
        self.catalogo.fechar()

    def test_busca_por_termo_nao_diferencia_maiusculas(self):
        resultados = self.catalogo.listar(busca="AGENTE")
        self.assertEqual(["Prefeitura de Aurora"], [item.nome for item in resultados])

    def test_filtros_de_busca_e_cidade_sao_combinados(self):
        resultados = self.catalogo.listar(busca="técnico", cidade="Horizonte")
        self.assertEqual(["Câmara de Horizonte"], [item.nome for item in resultados])

    def test_filtros_sem_correspondencia_retornam_lista_vazia(self):
        self.assertEqual([], self.catalogo.listar(cidade="Cidade inexistente"))

    def test_concurso_criado_permanece_apos_reabrir_o_banco(self):
        with tempfile.TemporaryDirectory() as diretorio:
            caminho_banco = Path(diretorio) / "concursos.sqlite3"
            catalogo = CatalogoConcursos([], caminho_banco)
            criado = catalogo.criar(Concurso("Prefeitura de Teste", "Teste", "PR", "Analista", "Aberto", 25))
            catalogo.fechar()

            reaberto = CatalogoConcursos(database_path=caminho_banco)
            recuperado = reaberto.obter(criado.id)
            self.assertIsNotNone(recuperado)
            assert recuperado is not None
            self.assertEqual(criado.id, recuperado.id)
            self.assertEqual("Prefeitura de Teste", recuperado.nome)
            reaberto.fechar()

    def test_banco_vazio_apos_exclusao_nao_resemeia_dados_de_demo(self):
        with tempfile.TemporaryDirectory() as diretorio:
            caminho_banco = Path(diretorio) / "concursos.sqlite3"
            catalogo = CatalogoConcursos([], caminho_banco)
            criado = catalogo.criar(Concurso("Único Concurso", "Teste", "PR", "Analista", "Aberto", 0))
            catalogo.remover(criado.id)
            catalogo.fechar()

            reaberto = CatalogoConcursos(database_path=caminho_banco)
            self.assertEqual([], reaberto.listar())
            reaberto.fechar()


class RotasCatalogoTests(unittest.TestCase):
    def setUp(self):
        self.diretorio_temporario = tempfile.TemporaryDirectory()
        raiz_temporaria = Path(self.diretorio_temporario.name)
        self.pdf_folder = raiz_temporaria / "pdfs"
        self.app = create_app(
            testing=True,
            database_path=raiz_temporaria / "concursos.sqlite3",
            upload_folder=self.pdf_folder,
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.app.extensions["catalogo_concursos"].fechar()
        self.diretorio_temporario.cleanup()

    def token_csrf(self, resposta):
        correspondencia = re.search(rb'name="csrf_token" value="([^"]+)"', resposta.data)
        self.assertIsNotNone(correspondencia)
        if correspondencia is None:
            raise AssertionError("Token CSRF não encontrado no formulário.")
        return correspondencia.group(1).decode()

    @staticmethod
    def dados_concurso(token, **sobrescritos):
        dados = {
            "csrf_token": token,
            "nome": "Prefeitura de Teste Administrativo",
            "cidade": "Teste",
            "estado": "pr",
            "cargo": "Agente Administrativo",
            "status": "Edital publicado",
            "preco": "29,90",
        }
        dados.update(sobrescritos)
        return dados

    def test_pagina_inicial_apresenta_catalogo_e_filtros(self):
        resposta = self.client.get("/")
        self.assertEqual(200, resposta.status_code)
        self.assertIn("RB Concursos".encode(), resposta.data)
        self.assertIn(b"Prefeitura de Quatro Barras", resposta.data)
        self.assertIn(b"Todas as cidades", resposta.data)
        self.assertIn(b"/imagens/logo.png", resposta.data)
        self.assertIn(b"Painel administrativo", resposta.data)

    def test_pagina_material_exibe_detalhes_e_area_de_compra_reservada(self):
        resposta = self.client.get("/materiais/Prefeitura%20de%20Quatro%20Barras")
        self.assertEqual(200, resposta.status_code)
        self.assertIn(b"Prefeitura de Quatro Barras", resposta.data)
        self.assertIn(b"Agente Administrativo", resposta.data)
        self.assertIn("Adquirir material".encode(), resposta.data)
        self.assertIn(b"Continuar para pagamento", resposta.data)

    def test_pagina_material_inexistente_retorna_404(self):
        resposta = self.client.get("/materiais/Material%20inexistente")
        self.assertEqual(404, resposta.status_code)

    def test_painel_e_restrito_a_conexoes_locais(self):
        self.assertEqual(200, self.client.get("/admin").status_code)
        resposta = self.client.get("/admin", environ_overrides={"REMOTE_ADDR": "192.0.2.10"})
        self.assertEqual(403, resposta.status_code)

    def test_aprovacao_demonstrativa_fica_desativada_em_producao(self):
        with tempfile.TemporaryDirectory() as diretorio, patch.dict(
            os.environ,
            {"PICPAY_ENABLED": "false", "DEMO_PAYMENT_APPROVAL": "false"},
        ):
            raiz_temporaria = Path(diretorio)
            app = create_app(
                database_path=raiz_temporaria / "concursos.sqlite3",
                upload_folder=raiz_temporaria / "pdfs",
            )
            try:
                self.assertFalse(app.config["PICPAY_ENABLED"])
                self.assertFalse(app.config["DEMO_PAYMENT_APPROVAL"])
                resposta = app.test_client().post("/pagamentos/1/simular-aprovacao")
                self.assertEqual(404, resposta.status_code)
            finally:
                app.extensions["catalogo_concursos"].fechar()

    def test_crud_cria_edita_e_exclui_concurso(self):
        resposta = self.client.get("/admin/concursos/novo")
        token = self.token_csrf(resposta)
        resposta = self.client.post("/admin/concursos", data=self.dados_concurso(token))
        self.assertEqual(302, resposta.status_code)
        itens = self.client.get("/api/concursos?q=Teste%20Administrativo").get_json()
        self.assertEqual(1, len(itens))
        item = itens[0]
        self.assertEqual("PR", item["estado"])
        self.assertEqual(29.9, item["preco"])

        resposta = self.client.get(f"/admin/concursos/{item['id']}/editar")
        token = self.token_csrf(resposta)
        self.client.post(
            f"/admin/concursos/{item['id']}/editar",
            data=self.dados_concurso(token, nome="Prefeitura Teste Atualizada", cidade="Nova Cidade"),
        )
        atualizados = self.client.get("/api/concursos?q=Atualizada").get_json()
        self.assertEqual("Nova Cidade", atualizados[0]["cidade"])

        painel = self.client.get("/admin")
        token = self.token_csrf(painel)
        resposta = self.client.post(
            f"/admin/concursos/{item['id']}/excluir", data={"csrf_token": token}
        )
        self.assertEqual(302, resposta.status_code)
        self.assertEqual([], self.client.get("/api/concursos?q=Atualizada").get_json())

    def test_operacoes_de_escrita_exigem_token_csrf(self):
        resposta = self.client.post("/admin/concursos", data=self.dados_concurso(""))
        self.assertEqual(400, resposta.status_code)

    def test_cadastro_rejeita_campos_invalidos_e_nome_duplicado(self):
        token = self.token_csrf(self.client.get("/admin/concursos/novo"))
        dados = self.dados_concurso(token, estado="PRX")
        self.assertEqual(400, self.client.post("/admin/concursos", data=dados).status_code)
        dados = self.dados_concurso(token)
        self.assertEqual(302, self.client.post("/admin/concursos", data=dados).status_code)
        self.assertEqual(409, self.client.post("/admin/concursos", data=dados).status_code)
        for preco in ("-1", "nan"):
            resposta = self.client.post(
                "/admin/concursos",
                data=self.dados_concurso(token, nome=f"Preço inválido {preco}", preco=preco),
            )
            self.assertEqual(400, resposta.status_code)

    def test_upload_pdf_valido_fica_privado_e_nao_e_entregue_publicamente(self):
        token = self.token_csrf(self.client.get("/admin/concursos/novo"))
        dados = self.dados_concurso(token)
        stream = BytesIO(b"%PDF-1.4\nconteudo de teste")
        dados["pdf"] = (stream, "apostila.pdf")
        resposta = self.client.post("/admin/concursos", data=dados, content_type="multipart/form-data")
        stream.close()
        self.assertEqual(302, resposta.status_code)
        item = self.client.get("/api/concursos?q=Teste%20Administrativo").get_json()[0]
        self.assertTrue(item["pdf_disponivel"])
        self.assertNotIn("pdf_filename", item)
        arquivos = list(self.pdf_folder.glob("*.pdf"))
        self.assertEqual(1, len(arquivos))
        self.assertTrue(arquivos[0].read_bytes().startswith(b"%PDF-"))
        self.assertEqual(404, self.client.get(f"/private_pdfs/{arquivos[0].name}").status_code)

        resposta = self.client.get(f"/admin/concursos/{item['id']}/editar")
        token = self.token_csrf(resposta)
        resposta = self.client.post(
            f"/admin/concursos/{item['id']}/editar",
            data=self.dados_concurso(token, status="Atualizado sem novo anexo"),
        )
        self.assertEqual(302, resposta.status_code)
        self.assertTrue(arquivos[0].exists())

        resposta = self.client.get(f"/admin/concursos/{item['id']}/editar")
        token = self.token_csrf(resposta)
        novo_stream = BytesIO(b"%PDF-1.7\nnovo conteudo")
        dados_atualizados = self.dados_concurso(token, nome="Concurso com PDF novo")
        dados_atualizados["pdf"] = (novo_stream, "substituto.pdf")
        resposta = self.client.post(
            f"/admin/concursos/{item['id']}/editar",
            data=dados_atualizados,
            content_type="multipart/form-data",
        )
        novo_stream.close()
        self.assertEqual(302, resposta.status_code)
        self.assertFalse(arquivos[0].exists())
        novos_arquivos = list(self.pdf_folder.glob("*.pdf"))
        self.assertEqual(1, len(novos_arquivos))

        resposta = self.client.post(
            f"/admin/concursos/{item['id']}/excluir",
            data={"csrf_token": self.token_csrf(self.client.get("/admin"))},
        )
        self.assertEqual(302, resposta.status_code)
        self.assertFalse(novos_arquivos[0].exists())

    def test_upload_rejeita_extensao_e_assinatura_invalidas(self):
        token = self.token_csrf(self.client.get("/admin/concursos/novo"))
        for nome, conteudo in (("apostila.txt", b"%PDF-1.4"), ("apostila.pdf", b"nao e pdf")):
            dados = self.dados_concurso(token, nome=f"Concurso {nome}")
            stream = BytesIO(conteudo)
            dados["pdf"] = (stream, nome)
            resposta = self.client.post("/admin/concursos", data=dados, content_type="multipart/form-data")
            stream.close()
            self.assertEqual(400, resposta.status_code)
        self.assertEqual([], list(self.pdf_folder.glob("*.pdf")))

    def test_upload_acima_do_limite_retorna_413(self):
        self.assertEqual(25 * 1024 * 1024, self.app.config["MAX_CONTENT_LENGTH"])
        self.app.config["MAX_CONTENT_LENGTH"] = 1024
        token = self.token_csrf(self.client.get("/admin/concursos/novo"))
        dados = self.dados_concurso(token)
        stream = BytesIO(b"%PDF-" + b"0" * 2048)
        dados["pdf"] = (stream, "grande.pdf")
        resposta = self.client.post("/admin/concursos", data=dados, content_type="multipart/form-data")
        stream.close()
        self.assertEqual(413, resposta.status_code)

    def test_logo_png_e_servida_com_tipo_de_conteudo_correto(self):
        with self.client.get("/imagens/logo.png") as resposta:
            self.assertEqual(200, resposta.status_code)
            self.assertEqual("image/png", resposta.mimetype)
            self.assertTrue(resposta.data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_api_filtra_por_busca_e_cidade(self):
        resposta = self.client.get("/api/concursos?q=Joinville&cidade=Joinville")
        self.assertEqual(200, resposta.status_code)
        self.assertEqual(["Câmara Municipal de Joinville"], [item["nome"] for item in resposta.get_json()])

    def test_api_retorna_lista_vazia_quando_nao_ha_resultados(self):
        resposta = self.client.get("/api/concursos?q=sem-resultado-xyz")
        self.assertEqual(200, resposta.status_code)
        self.assertEqual([], resposta.get_json())

    def test_pagina_inicial_contem_dois_links_whatsapp_sem_numeros_visiveis(self):
        resposta = self.client.get("/")
        self.assertEqual(200, resposta.status_code)
        self.assertIn(b"https://wa.me/5541985061288", resposta.data)
        self.assertIn(b"https://wa.me/5541995029817", resposta.data)
        self.assertIn(b"WhatsApp 1", resposta.data)
        self.assertIn(b"WhatsApp 2", resposta.data)

    def test_checkout_solicita_apenas_email_e_individualiza_valor(self):
        concurso = self.app.extensions["catalogo_concursos"].obter(1)
        catalogo = self.app.extensions["catalogo_concursos"]
        catalogo.atualizar(concurso.id, concurso, "material-teste.pdf")
        pagina = self.client.get(f"/materiais/{concurso.id}/checkout")
        self.assertEqual(200, pagina.status_code)
        self.assertIn(b'name="email"', pagina.data)
        self.assertNotIn(b'name="cpf"', pagina.data)
        self.assertIn(b"39,90", pagina.data)

    def test_checkout_rejeita_email_invalido(self):
        concurso = self.app.extensions["catalogo_concursos"].obter(1)
        catalogo = self.app.extensions["catalogo_concursos"]
        catalogo.atualizar(concurso.id, concurso, "material-teste.pdf")
        resposta = self.client.post("/materiais/1/checkout", data={"email": "email-invalido"})
        self.assertEqual(400, resposta.status_code)
        self.assertIn("e-mail válido".encode(), resposta.data)

    def test_checkout_sem_pdf_mostra_material_indisponivel_e_nao_cria_pedido(self):
        catalogo = self.app.extensions["catalogo_concursos"]
        concurso = catalogo.obter(1)
        catalogo.atualizar(concurso.id, concurso, None)

        pagina = self.client.get(f"/materiais/{concurso.id}/checkout")
        self.assertEqual(200, pagina.status_code)
        self.assertIn("material indisponível no momento".encode(), pagina.data)
        self.assertNotIn(b'name="email"', pagina.data)
        self.assertNotIn(b"Continuar para pagamento", pagina.data)

        resposta = self.client.post(f"/materiais/{concurso.id}/checkout", data={"email": "cliente@example.com"})
        self.assertEqual(400, resposta.status_code)
        self.assertIn("material indisponível no momento".encode(), resposta.data)

    def test_pedido_pendente_bloqueia_entrega_e_aprovacao_libera_pdf(self):
        concurso = self.app.extensions["catalogo_concursos"].obter(1)
        catalogo = self.app.extensions["catalogo_concursos"]
        self.pdf_folder.mkdir(parents=True, exist_ok=True)
        nome_pdf = "material-teste.pdf"
        (self.pdf_folder / nome_pdf).write_bytes(b"%PDF-1.4\nmaterial protegido")
        catalogo.atualizar(concurso.id, concurso, nome_pdf)

        resposta = self.client.post("/materiais/1/checkout", data={"email": "cliente@example.com"})
        self.assertEqual(302, resposta.status_code)
        pedido_id = int(resposta.headers["Location"].rstrip("/").split("/")[-1])
        pedido = catalogo.obter_pedido(pedido_id)
        self.assertEqual("pendente", pedido["status"])
        self.assertEqual(39.9, pedido["preco"])
        self.assertEqual("cliente@example.com", pedido["email"])
        self.assertEqual(403, self.client.get(f"/entregas/{pedido['delivery_token']}").status_code)

        aprovado = self.client.post(f"/pagamentos/{pedido_id}/simular-aprovacao")
        self.assertEqual(302, aprovado.status_code)
        entrega = self.client.get(f"/entregas/{pedido['delivery_token']}")
        self.assertEqual(200, entrega.status_code)
        self.assertEqual("application/pdf", entrega.mimetype)
        self.assertIn(b"%PDF-", entrega.data)

    def test_checkout_sem_pdf_bloqueia_a_criacao_do_pedido(self):
        catalogo = self.app.extensions["catalogo_concursos"]
        concurso = catalogo.obter(1)
        if concurso is None:
            self.fail("Concurso 1 não encontrado no fixture.")
        catalogo.atualizar(concurso.id, concurso, None)

        pagina = self.client.get(f"/materiais/{concurso.id}/checkout")
        self.assertEqual(200, pagina.status_code)
        self.assertIn("material indisponível no momento".encode(), pagina.data)

        resposta = self.client.post("/materiais/1/checkout", data={"email": "cliente@example.com"})
        self.assertEqual(400, resposta.status_code)
        self.assertIn("material indisponível no momento".encode(), resposta.data)

    def test_webhook_picpay_fica_preparado_sem_confirmar_pagamento(self):
        resposta = self.client.post("/pagamentos/picpay/webhook", json={"reference": "teste"})
        self.assertEqual(501, resposta.status_code)
        self.assertEqual("not_configured", resposta.get_json()["status"])


if __name__ == "__main__":
    unittest.main()