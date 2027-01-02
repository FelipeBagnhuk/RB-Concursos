from dataclasses import asdict, dataclass
from ipaddress import ip_address
from typing import Iterable
import logging
import math
from pathlib import Path
import secrets
import shutil
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from dotenv import load_dotenv
import os
import re

from flask import Flask, abort, flash, get_flashed_messages, jsonify, redirect, render_template, request, send_file, send_from_directory, session, url_for
from flask.views import MethodView

from google_oauth import GoogleOAuthConfigurationError, GoogleOAuthError, GoogleOAuthService


class RedactOAuthAuthorizationLogFilter(logging.Filter):
    _authorization_query = re.compile(r"((?:/oauth/google/callback|GET /)\?)[^\s\"]+")

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted_message = self._authorization_query.sub(r"\1[query redacted]", message)
        if redacted_message != message:
            record.msg = redacted_message
            record.args = ()
        return True


def configure_oauth_log_redaction() -> None:
    authorization_filter = RedactOAuthAuthorizationLogFilter()
    for logger_name in ("werkzeug", "gunicorn.access", "google_auth_oauthlib.flow"):
        logger = logging.getLogger(logger_name)
        if not any(isinstance(item, RedactOAuthAuthorizationLogFilter) for item in logger.filters):
            logger.addFilter(authorization_filter)


@dataclass(frozen=True)
class Concurso:
    nome: str
    cidade: str
    estado: str
    cargo: str
    status: str
    preco: float
    checkout_url: str = "#"
    id: int = 0
    pdf_disponivel: bool = False

    def to_dict(self) -> dict[str, str | float]:
        return asdict(self)


class CatalogoConcursos:
    def __init__(
        self,
        concursos: Iterable[Concurso] | None = None,
        database_path: str | Path = ":memory:",
    ) -> None:
        self.database_path = str(database_path)
        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(self.database_path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS app_metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS concursos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL UNIQUE,
                cidade TEXT NOT NULL,
                estado TEXT NOT NULL,
                cargo TEXT NOT NULL,
                status TEXT NOT NULL,
                preco REAL NOT NULL CHECK (preco >= 0),
                checkout_url TEXT NOT NULL DEFAULT '#',
                pdf_filename TEXT
            );
            CREATE TABLE IF NOT EXISTS pedidos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                concurso_id INTEGER NOT NULL,
                email TEXT NOT NULL,
                preco REAL NOT NULL CHECK (preco >= 0),
                status TEXT NOT NULL DEFAULT 'pendente'
                    CHECK (status IN ('pendente', 'aprovado', 'cancelado', 'expirado')),
                delivery_token TEXT NOT NULL UNIQUE,
                provider TEXT NOT NULL DEFAULT 'local_demo',
                provider_reference TEXT,
                created_at TEXT NOT NULL,
                approved_at TEXT,
                FOREIGN KEY (concurso_id) REFERENCES concursos(id) ON DELETE CASCADE
            )
            """
        )
        seeded = self._connection.execute(
            "SELECT value FROM app_metadata WHERE key = 'demo_seeded'"
        ).fetchone()
        if seeded is None:
            with self._connection:
                total = self._connection.execute("SELECT COUNT(*) FROM concursos").fetchone()[0]
                if total == 0:
                    self._connection.executemany(
                        """INSERT INTO concursos
                        (nome, cidade, estado, cargo, status, preco, checkout_url)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        [
                            (item.nome, item.cidade, item.estado, item.cargo, item.status, item.preco, item.checkout_url)
                            for item in (concursos if concursos is not None else self._catalogo_demo())
                        ],
                    )
                self._connection.execute(
                    "INSERT INTO app_metadata (key, value) VALUES ('demo_seeded', 'true')"
                )

    def fechar(self) -> None:
        with self._lock:
            self._connection.close()

    @staticmethod
    def _catalogo_demo() -> list[Concurso]:
        return [
            Concurso("Prefeitura de Quatro Barras", "Quatro Barras", "PR", "Agente Administrativo", "Inscrições abertas", 39.90),
            Concurso("Câmara Municipal de Joinville", "Joinville", "SC", "Assistente Legislativo", "Edital publicado", 44.90),
            Concurso("Prefeitura de Ponta Grossa", "Ponta Grossa", "PR", "Professor de Educação Básica", "Inscrições abertas", 49.90),
            Concurso("Autarquia de Água e Esgoto", "Campo Largo", "PR", "Técnico em Saneamento", "Novo material", 34.90),
            Concurso("Prefeitura de Itajaí", "Itajaí", "SC", "Agente de Saúde", "Edital publicado", 39.90),
            Concurso("Câmara Municipal de Londrina", "Londrina", "PR", "Técnico Legislativo", "Inscrições abertas", 42.90),
        ]

    def listar(self, busca: str = "", cidade: str = "", cargo: str = "") -> list[Concurso]:
        termos = busca.casefold().strip()
        cidade_filtro = cidade.casefold().strip()
        cargo_filtro = cargo.casefold().strip()
        with self._lock:
            rows = self._connection.execute("SELECT * FROM concursos ORDER BY id").fetchall()
        resultados = []

        for row in rows:
            concurso = self._converter(row)
            texto = f"{concurso.nome} {concurso.cidade} {concurso.estado} {concurso.cargo}".casefold()
            if termos and termos not in texto:
                continue
            if cidade_filtro and cidade_filtro not in concurso.cidade.casefold():
                continue
            if cargo_filtro and cargo_filtro not in concurso.cargo.casefold():
                continue
            resultados.append(concurso)

        return resultados

    @staticmethod
    def _converter(row: sqlite3.Row) -> Concurso:
        return Concurso(
            nome=row["nome"],
            cidade=row["cidade"],
            estado=row["estado"],
            cargo=row["cargo"],
            status=row["status"],
            preco=row["preco"],
            checkout_url=row["checkout_url"],
            id=row["id"],
            pdf_disponivel=row["pdf_filename"] is not None,
        )

    def obter(self, identificador: int | str) -> Concurso | None:
        coluna = "id" if isinstance(identificador, int) else "nome"
        with self._lock:
            row = self._connection.execute(
                f"SELECT * FROM concursos WHERE {coluna} = ?", (identificador,)
            ).fetchone()
        return self._converter(row) if row else None

    def obter_pdf_filename(self, concurso_id: int) -> str | None:
        with self._lock:
            row = self._connection.execute(
                "SELECT pdf_filename FROM concursos WHERE id = ?", (concurso_id,)
            ).fetchone()
        return row["pdf_filename"] if row else None

    def criar(self, concurso: Concurso, pdf_filename: str | None = None) -> Concurso:
        with self._lock, self._connection:
            cursor = self._connection.execute(
                """INSERT INTO concursos
                (nome, cidade, estado, cargo, status, preco, checkout_url, pdf_filename)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (concurso.nome, concurso.cidade, concurso.estado, concurso.cargo,
                 concurso.status, concurso.preco, concurso.checkout_url, pdf_filename),
            )
            if cursor.lastrowid is None:
                raise sqlite3.DatabaseError("Não foi possível obter o ID do concurso criado.")
            concurso_id = cursor.lastrowid
        criado = self.obter(concurso_id)
        if criado is None:
            raise sqlite3.DatabaseError("O concurso criado não pôde ser recuperado.")
        return criado

    def atualizar(self, concurso_id: int, concurso: Concurso, pdf_filename: str | None) -> Concurso | None:
        with self._lock, self._connection:
            cursor = self._connection.execute(
                """UPDATE concursos SET nome = ?, cidade = ?, estado = ?, cargo = ?,
                status = ?, preco = ?, checkout_url = ?, pdf_filename = ? WHERE id = ?""",
                (concurso.nome, concurso.cidade, concurso.estado, concurso.cargo,
                 concurso.status, concurso.preco, concurso.checkout_url, pdf_filename, concurso_id),
            )
            if cursor.rowcount == 0:
                return None
        return self.obter(concurso_id)

    def remover(self, concurso_id: int) -> tuple[Concurso, str | None] | None:
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT * FROM concursos WHERE id = ?", (concurso_id,)
            ).fetchone()
            if row is None:
                return None
            concurso = self._converter(row)
            pdf_filename = row["pdf_filename"]
            self._connection.execute("DELETE FROM concursos WHERE id = ?", (concurso_id,))
        return concurso, pdf_filename

    def criar_pedido(self, concurso_id: int, email: str) -> dict[str, object] | None:
        with self._lock:
            concurso = self._connection.execute(
                "SELECT * FROM concursos WHERE id = ?", (concurso_id,)
            ).fetchone()
            if concurso is None:
                return None
            delivery_token = secrets.token_urlsafe(32)
            created_at = datetime.now(timezone.utc).isoformat()
            with self._connection:
                cursor = self._connection.execute(
                    """INSERT INTO pedidos
                    (concurso_id, email, preco, status, delivery_token, provider, created_at)
                    VALUES (?, ?, ?, 'pendente', ?, 'local_demo', ?)""",
                    (concurso_id, email, concurso["preco"], delivery_token, created_at),
                )
                if cursor.lastrowid is None:
                    raise sqlite3.DatabaseError("Não foi possível obter o ID do pedido criado.")
                pedido_id = cursor.lastrowid
        return self.obter_pedido(pedido_id)

    def obter_pedido(self, pedido_id: int) -> dict[str, object] | None:
        with self._lock:
            row = self._connection.execute(
                """SELECT p.*, c.nome, c.cidade, c.estado, c.cargo, c.pdf_filename
                FROM pedidos p JOIN concursos c ON c.id = p.concurso_id WHERE p.id = ?""",
                (pedido_id,),
            ).fetchone()
        return dict(row) if row else None

    def obter_pedido_por_token(self, delivery_token: str) -> dict[str, object] | None:
        with self._lock:
            row = self._connection.execute(
                """SELECT p.*, c.nome, c.cidade, c.estado, c.cargo, c.pdf_filename
                FROM pedidos p JOIN concursos c ON c.id = p.concurso_id
                WHERE p.delivery_token = ?""",
                (delivery_token,),
            ).fetchone()
        return dict(row) if row else None

    def aprovar_pedido(self, pedido_id: int, provider_reference: str | None = None) -> dict[str, object] | None:
        with self._lock, self._connection:
            cursor = self._connection.execute(
                """UPDATE pedidos SET status = 'aprovado', approved_at = ?,
                provider_reference = ? WHERE id = ?""",
                (datetime.now(timezone.utc).isoformat(), provider_reference, pedido_id),
            )
            if cursor.rowcount == 0:
                return None
        return self.obter_pedido(pedido_id)


class PaginaCatalogo(MethodView):
    def __init__(self, catalogo: CatalogoConcursos) -> None:
        self.catalogo = catalogo

    def get(self):
        concursos = self.catalogo.listar()
        cidades = sorted({concurso.cidade for concurso in concursos})
        return render_template("index.html", concursos=concursos, cidades=cidades)


class PaginaMaterial(MethodView):
    def __init__(self, catalogo: CatalogoConcursos) -> None:
        self.catalogo = catalogo

    def get(self, concurso_id: int | None = None, nome: str | None = None):
        concurso = None
        if concurso_id is not None:
            concurso = self.catalogo.obter(concurso_id)
        elif nome:
            concurso = self.catalogo.obter(nome)
        if concurso is None:
            abort(404)
        return render_template("material.html", concurso=concurso)


class ApiCatalogo(MethodView):
    def __init__(self, catalogo: CatalogoConcursos) -> None:
        self.catalogo = catalogo

    def get(self):
        concursos = self.catalogo.listar(
            busca=request.args.get("q", ""),
            cidade=request.args.get("cidade", ""),
            cargo=request.args.get("cargo", ""),
        )
        return jsonify([concurso.to_dict() for concurso in concursos])


class ArquivoDeImagem(MethodView):
    def __init__(self, diretorio: str) -> None:
        self.diretorio = diretorio

    def get(self, nome_arquivo: str):
        return send_from_directory(self.diretorio, nome_arquivo)


def sincronizar_snapshot_local(app: Flask) -> None:
    configured_database = os.getenv("DATABASE_PATH")
    configured_pdf_folder = os.getenv("PRIVATE_PDF_FOLDER")
    if not configured_database or not configured_pdf_folder:
        return

    persistent_database = Path(configured_database)
    persistent_database.parent.mkdir(parents=True, exist_ok=True)
    source_database = Path(app.root_path) / "instance" / "concursos.sqlite3"
    pdfs_fonte: set[str] = set()
    pdfs_anteriores: set[str] = set()
    if not persistent_database.exists() and source_database.is_file():
        shutil.copy2(source_database, persistent_database)
    elif persistent_database.exists() and source_database.is_file():
        with sqlite3.connect(source_database) as fonte, sqlite3.connect(persistent_database) as persistente:
            fonte.row_factory = sqlite3.Row
            persistente.execute(
                "CREATE TABLE IF NOT EXISTS sincronizacao_snapshot (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)"
            )
            persistente.commit()
            anterior_row = persistente.execute(
                "SELECT valor FROM sincronizacao_snapshot WHERE chave = 'concursos'"
            ).fetchone()
            anteriores = set(anterior_row[0].split("\n")) if anterior_row and anterior_row[0] else set()
            fontes_rows = fonte.execute("SELECT * FROM concursos").fetchall()
            fontes = {row["nome"] for row in fontes_rows}
            pdfs_fonte = {row["pdf_filename"] for row in fontes_rows if row["pdf_filename"]}
            anterior_pdf_row = persistente.execute(
                "SELECT valor FROM sincronizacao_snapshot WHERE chave = 'pdfs'"
            ).fetchone()
            pdfs_anteriores = set(anterior_pdf_row[0].split("\n")) if anterior_pdf_row and anterior_pdf_row[0] else set()

            deletados_locais = anteriores - fontes
            for nome in deletados_locais:
                persistente.execute("DELETE FROM concursos WHERE nome = ?", (nome,))

            for row in fontes_rows:
                persistente.execute(
                    """INSERT INTO concursos
                    (nome, cidade, estado, cargo, status, preco, checkout_url, pdf_filename)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(nome) DO UPDATE SET
                        cidade = excluded.cidade,
                        estado = excluded.estado,
                        cargo = excluded.cargo,
                        status = excluded.status,
                        preco = excluded.preco,
                        checkout_url = excluded.checkout_url,
                        pdf_filename = excluded.pdf_filename""",
                    (
                        row["nome"], row["cidade"], row["estado"], row["cargo"],
                        row["status"], row["preco"], row["checkout_url"], row["pdf_filename"],
                    ),
                )

            persistente.execute(
                "INSERT INTO sincronizacao_snapshot (chave, valor) VALUES ('concursos', ?) "
                "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                ("\n".join(sorted(fontes)),),
            )
            persistente.execute(
                "INSERT INTO sincronizacao_snapshot (chave, valor) VALUES ('pdfs', ?) "
                "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                ("\n".join(sorted(pdfs_fonte)),),
            )
            persistente.commit()

    persistent_pdf_folder = Path(configured_pdf_folder)
    persistent_pdf_folder.mkdir(parents=True, exist_ok=True)
    source_pdf_folder = Path(app.root_path) / "instance" / "private_pdfs"
    if pdfs_anteriores:
        for pdf_name in pdfs_anteriores - pdfs_fonte:
            (persistent_pdf_folder / pdf_name).unlink(missing_ok=True)
    if source_pdf_folder.is_dir():
        for source_pdf in source_pdf_folder.glob("*.pdf"):
            target_pdf = persistent_pdf_folder / source_pdf.name
            if not target_pdf.exists():
                shutil.copy2(source_pdf, target_pdf)


def create_app(
    testing: bool = False,
    database_path: str | Path | None = None,
    upload_folder: str | Path | None = None,
) -> Flask:
    load_dotenv(Path(__file__).parent.parent / ".env.local")
    configure_oauth_log_redaction()
    app = Flask(__name__)
    app.config["TESTING"] = testing
    app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024
    if not testing:
        sincronizar_snapshot_local(app)
    pdf_folder = upload_folder or os.getenv("PRIVATE_PDF_FOLDER")
    app.config["PRIVATE_PDF_FOLDER"] = str(
        Path(pdf_folder) if pdf_folder else Path(app.instance_path) / "private_pdfs"
    )
    Path(app.config["PRIVATE_PDF_FOLDER"]).mkdir(parents=True, exist_ok=True)
    app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    if database_path is None:
        configured_database = os.getenv("DATABASE_PATH")
        if testing:
            database_path = ":memory:"
        elif configured_database:
            database_path = Path(configured_database)
        else:
            database_path = Path(app.instance_path) / "concursos.sqlite3"
    if isinstance(database_path, Path):
        database_path.parent.mkdir(parents=True, exist_ok=True)
    catalogo = CatalogoConcursos(database_path=database_path)
    app.extensions["catalogo_concursos"] = catalogo
    app.add_url_rule("/", view_func=PaginaCatalogo.as_view("pagina_catalogo", catalogo))
    app.add_url_rule(
        "/materiais/<int:concurso_id>",
        view_func=PaginaMaterial.as_view("pagina_material", catalogo),
    )
    app.add_url_rule(
        "/materiais/<path:nome>",
        view_func=PaginaMaterial.as_view("pagina_material_nome", catalogo),
    )
    app.add_url_rule("/api/concursos", view_func=ApiCatalogo.as_view("api_catalogo", catalogo))
    app.add_url_rule(
        "/imagens/<path:nome_arquivo>",
        view_func=ArquivoDeImagem.as_view("arquivo_de_imagem", f"{app.root_path}/imagens"),
    )

    @app.before_request
    def proteger_painel_local():
        if request.path.startswith("/admin"):
            try:
                if not ip_address(request.remote_addr or "").is_loopback:
                    abort(403)
            except ValueError:
                abort(403)
            if request.method == "POST":
                enviado = request.form.get("csrf_token", "")
                esperado = session.get("admin_csrf_token", "")
                if not esperado or not secrets.compare_digest(enviado, esperado):
                    abort(400)

    def renderizar_formulario(concurso: Concurso | None = None, erro: str | None = None, status: int = 200):
        token = session.setdefault("admin_csrf_token", secrets.token_urlsafe(32))
        return render_template("admin_form.html", concurso=concurso, erro=erro, csrf_token=token), status

    @app.post("/admin/google-drive/connect")
    def conectar_google_drive():
        try:
            GoogleOAuthService().connect_and_store_refresh_token()
        except GoogleOAuthConfigurationError as exc:
            abort(503, description=str(exc))
        except GoogleOAuthError as exc:
            flash(str(exc), "error")
            return redirect(url_for("painel_administrativo"))

        flash("Conta Google conectada. O token foi salvo localmente em .env.local e não foi exibido.", "success")
        return redirect(url_for("painel_administrativo"))

    def ler_formulario() -> Concurso:
        campos = {nome: request.form.get(nome, "").strip() for nome in
                  ("nome", "cidade", "estado", "cargo", "status", "preco")}
        if any(not campos[nome] for nome in ("nome", "cidade", "estado", "cargo", "status", "preco")):
            raise ValueError("Preencha todos os campos obrigatórios.")
        limites = {"nome": 160, "cidade": 100, "cargo": 140, "status": 80}
        if any(len(campos[nome]) > limite for nome, limite in limites.items()):
            raise ValueError("Um ou mais campos excedem o tamanho máximo permitido.")
        estado = campos["estado"].upper()
        if len(estado) != 2 or not estado.isalpha():
            raise ValueError("Informe a sigla do estado com duas letras.")
        try:
            preco = float(campos["preco"].replace(",", "."))
        except ValueError as exc:
            raise ValueError("Informe um preço válido.") from exc
        if not math.isfinite(preco) or preco < 0:
            raise ValueError("O preço deve ser um valor positivo ou zero.")
        return Concurso(campos["nome"], campos["cidade"], estado, campos["cargo"], campos["status"], preco)

    def salvar_pdf():
        arquivo = request.files.get("pdf")
        if arquivo is None:
            return None
        if not arquivo.filename:
            arquivo.close()
            return None
        try:
            if Path(arquivo.filename).suffix.casefold() != ".pdf":
                raise ValueError("Anexe um arquivo com extensão PDF.")
            assinatura = arquivo.stream.read(5)
            arquivo.stream.seek(0)
            if assinatura != b"%PDF-":
                raise ValueError("O arquivo enviado não parece ser um PDF válido.")
            nome_privado = f"{uuid.uuid4().hex}.pdf"
            diretorio = Path(app.config["PRIVATE_PDF_FOLDER"])
            diretorio.mkdir(parents=True, exist_ok=True)
            arquivo.save(diretorio / nome_privado)
            return nome_privado
        finally:
            arquivo.close()

    @app.get("/admin")
    def painel_administrativo():
        concursos = catalogo.listar()
        token = session.setdefault("admin_csrf_token", secrets.token_urlsafe(32))
        return render_template("admin.html", concursos=concursos, csrf_token=token,
                               mensagens=get_flashed_messages(with_categories=True))

    @app.get("/admin/concursos/novo")
    def novo_concurso():
        return renderizar_formulario()

    @app.post("/admin/concursos")
    def criar_concurso():
        pdf_filename = None
        try:
            concurso = ler_formulario()
            pdf_filename = salvar_pdf()
            catalogo.criar(concurso, pdf_filename)
        except ValueError as exc:
            if pdf_filename:
                (Path(app.config["PRIVATE_PDF_FOLDER"]) / pdf_filename).unlink(missing_ok=True)
            return renderizar_formulario(erro=str(exc), status=400)
        except sqlite3.IntegrityError:
            if pdf_filename:
                (Path(app.config["PRIVATE_PDF_FOLDER"]) / pdf_filename).unlink(missing_ok=True)
            return renderizar_formulario(erro="Já existe um concurso com esse nome.", status=409)
        flash("Concurso cadastrado.", "success")
        return redirect(url_for("painel_administrativo"))

    @app.get("/admin/concursos/<int:concurso_id>/editar")
    def editar_concurso(concurso_id: int):
        concurso = catalogo.obter(concurso_id)
        if concurso is None:
            abort(404)
        return renderizar_formulario(concurso)

    @app.post("/admin/concursos/<int:concurso_id>/editar")
    def atualizar_concurso(concurso_id: int):
        existente = catalogo.obter(concurso_id)
        if existente is None:
            abort(404)
        pdf_filename = catalogo.obter_pdf_filename(concurso_id)
        novo_pdf = None
        try:
            concurso = ler_formulario()
            novo_pdf = salvar_pdf()
            atualizado = catalogo.atualizar(concurso_id, concurso, novo_pdf or pdf_filename)
        except ValueError as exc:
            if novo_pdf:
                (Path(app.config["PRIVATE_PDF_FOLDER"]) / novo_pdf).unlink(missing_ok=True)
            return renderizar_formulario(existente, erro=str(exc), status=400)
        except sqlite3.IntegrityError:
            if novo_pdf:
                (Path(app.config["PRIVATE_PDF_FOLDER"]) / novo_pdf).unlink(missing_ok=True)
            return renderizar_formulario(existente, erro="Já existe um concurso com esse nome.", status=409)
        if atualizado is None:
            abort(404)
        if novo_pdf and pdf_filename:
            (Path(app.config["PRIVATE_PDF_FOLDER"]) / pdf_filename).unlink(missing_ok=True)
        flash("Concurso atualizado.", "success")
        return redirect(url_for("painel_administrativo"))

    @app.post("/admin/concursos/<int:concurso_id>/excluir")
    def excluir_concurso(concurso_id: int):
        removido = catalogo.remover(concurso_id)
        if removido is None:
            abort(404)
        _, pdf_filename = removido
        if pdf_filename:
            (Path(app.config["PRIVATE_PDF_FOLDER"]) / pdf_filename).unlink(missing_ok=True)
        flash("Concurso removido.", "success")
        return redirect(url_for("painel_administrativo"))

    app.config.update(
        PICPAY_ENABLED=os.getenv("PICPAY_ENABLED", "false").casefold() == "true",
        PICPAY_TOKEN=os.getenv("PICPAY_TOKEN", ""),
        PICPAY_API_URL=os.getenv("PICPAY_API_URL", "https://appws.picpay.com/ecommerce/public/payments"),
        PICPAY_SELLER_TOKEN=os.getenv("PICPAY_SELLER_TOKEN", ""),
        PICPAY_CALLBACK_URL=os.getenv("PICPAY_CALLBACK_URL", "http://127.0.0.1:8000/pagamentos/picpay/webhook"),
        DEMO_PAYMENT_APPROVAL=os.getenv("DEMO_PAYMENT_APPROVAL", "true").casefold() == "true",
    )

    def validar_email(email: str) -> bool:
        email = email.strip()
        return 3 <= len(email) <= 254 and re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email) is not None

    @app.get("/materiais/<int:concurso_id>/checkout")
    def checkout_material(concurso_id: int):
        concurso = catalogo.obter(concurso_id)
        if concurso is None:
            abort(404)
        if not concurso.pdf_disponivel:
            return render_template(
                "checkout.html",
                concurso=concurso,
                erro="material indisponível no momento",
                material_indisponivel=True,
            )
        return render_template("checkout.html", concurso=concurso, erro=None)

    @app.post("/materiais/<int:concurso_id>/checkout")
    def criar_checkout_material(concurso_id: int):
        concurso = catalogo.obter(concurso_id)
        if concurso is None:
            abort(404)
        if not concurso.pdf_disponivel:
            return render_template(
                "checkout.html",
                concurso=concurso,
                erro="material indisponível no momento",
                material_indisponivel=True,
            ), 400
        email = request.form.get("email", "").strip().casefold()
        if not validar_email(email):
            return render_template("checkout.html", concurso=concurso, erro="Informe um e-mail válido."), 400
        pedido = catalogo.criar_pedido(concurso_id, email)
        if pedido is None:
            abort(404)
        if app.config["PICPAY_ENABLED"]:
            return render_template("checkout.html", concurso=concurso, pedido=pedido, erro="O redirecionamento ao PicPay será ativado após configurar o ambiente.")
        return redirect(url_for("status_pagamento", pedido_id=pedido["id"]))

    @app.get("/pagamentos/<int:pedido_id>")
    def status_pagamento(pedido_id: int):
        pedido = catalogo.obter_pedido(pedido_id)
        if pedido is None:
            abort(404)
        concurso_id = pedido["concurso_id"]
        if not isinstance(concurso_id, int):
            abort(500)
        concurso = catalogo.obter(concurso_id)
        return render_template("payment_status.html", pedido=pedido, concurso=concurso)

    @app.post("/pagamentos/<int:pedido_id>/simular-aprovacao")
    def simular_aprovacao(pedido_id: int):
        if not app.config["TESTING"] and not app.config["DEMO_PAYMENT_APPROVAL"]:
            abort(404)
        pedido = catalogo.aprovar_pedido(pedido_id, provider_reference="DEMO-LOCAL")
        if pedido is None:
            abort(404)
        pdf_filename = pedido["pdf_filename"]
        if not isinstance(pdf_filename, str) or not pdf_filename:
            return redirect(url_for("status_pagamento", pedido_id=pedido_id))
        caminho_pdf = Path(app.config["PRIVATE_PDF_FOLDER"]) / pdf_filename
        if not caminho_pdf.is_file():
            return redirect(url_for("status_pagamento", pedido_id=pedido_id))
        return redirect(url_for("entrega_material", delivery_token=pedido["delivery_token"]))

    @app.post("/pagamentos/picpay/webhook")
    def webhook_picpay():
        return jsonify({"status": "not_configured", "message": "Integração PicPay pendente"}), 501

    @app.get("/entregas/<delivery_token>")
    def entrega_material(delivery_token: str):
        pedido = catalogo.obter_pedido_por_token(delivery_token)
        if pedido is None or pedido["status"] != "aprovado":
            abort(403)
        pdf_filename = pedido["pdf_filename"]
        if not isinstance(pdf_filename, str) or not pdf_filename:
            abort(404)
        caminho_pdf = Path(app.config["PRIVATE_PDF_FOLDER"]) / pdf_filename
        if not caminho_pdf.is_file():
            abort(404)
        with caminho_pdf.open("rb") as pdf:
            conteudo = pdf.read()
        return app.response_class(
            conteudo,
            status=200,
            mimetype="application/pdf",
            headers={"Content-Disposition": f"inline; filename={pedido['nome']}.pdf"},
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)