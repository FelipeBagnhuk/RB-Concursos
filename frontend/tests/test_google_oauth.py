import logging
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from dotenv import dotenv_values
from google.auth.exceptions import RefreshError
from oauthlib.oauth2.rfc6749.errors import InvalidClientError, InvalidGrantError
from requests.exceptions import RequestException

from app import RedactOAuthAuthorizationLogFilter
from google_oauth import GoogleOAuthConfigurationError, GoogleOAuthError, GoogleOAuthService


class GoogleOAuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.credentials = {
            "client_id": "test-client-id",
            "client_secret": "test-client-secret",
        }

    def test_installed_flow_uses_desktop_client_pkce_and_drive_file_scope(self):
        flow = SimpleNamespace(run_local_server=Mock())
        with patch("google_oauth.InstalledAppFlow.from_client_config", return_value=flow) as create_flow:
            service = GoogleOAuthService(**self.credentials)
            service._create_installed_flow()

        (config,) = create_flow.call_args.args
        self.assertEqual("test-client-id", config["installed"]["client_id"])
        self.assertEqual("test-client-secret", config["installed"]["client_secret"])
        self.assertEqual(["http://localhost"], config["installed"]["redirect_uris"])
        self.assertEqual([GoogleOAuthService.SCOPE], create_flow.call_args.kwargs["scopes"])
        self.assertTrue(create_flow.call_args.kwargs["autogenerate_code_verifier"])

    def test_installed_flow_builds_offline_authorization_url_with_pkce(self):
        service = GoogleOAuthService(**self.credentials)
        flow = service._create_installed_flow()
        flow.redirect_uri = "http://localhost:49152/"

        authorization_url, _ = flow.authorization_url(prompt="consent")
        query = parse_qs(urlsplit(authorization_url).query)

        self.assertEqual(["test-client-id"], query["client_id"])
        self.assertEqual(["http://localhost:49152/"], query["redirect_uri"])
        self.assertEqual([GoogleOAuthService.SCOPE], query["scope"])
        self.assertEqual(["offline"], query["access_type"])
        self.assertEqual(["consent"], query["prompt"])
        self.assertEqual(["S256"], query["code_challenge_method"])
        self.assertTrue(query["code_challenge"][0])

    def test_missing_oauth_configuration_names_required_variables(self):
        service = GoogleOAuthService(client_id="", client_secret="")
        with self.assertRaisesRegex(GoogleOAuthConfigurationError, "GOOGLE_OAUTH_CLIENT_ID"):
            service.connect_and_store_refresh_token()

    def test_installed_flow_persists_refresh_token_without_returning_it(self):
        refresh_token = "test-refresh-token-never-rendered"
        credentials = SimpleNamespace(refresh_token=refresh_token)
        flow = SimpleNamespace(run_local_server=Mock(return_value=credentials))
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env.local"
            with (
                patch("google_oauth.InstalledAppFlow.from_client_config", return_value=flow),
                patch.dict(os.environ, {"GOOGLE_OAUTH_REFRESH_TOKEN": ""}),
            ):
                service = GoogleOAuthService(**self.credentials, env_file=env_file)
                result = service.connect_and_store_refresh_token()

                self.assertIsNone(result)
                self.assertEqual(
                    refresh_token,
                    dotenv_values(env_file)["GOOGLE_OAUTH_REFRESH_TOKEN"],
                )
                self.assertEqual(refresh_token, os.environ["GOOGLE_OAUTH_REFRESH_TOKEN"])
                flow.run_local_server.assert_called_once_with(
                    host="localhost",
                    port=0,
                    timeout_seconds=300,
                    authorization_prompt_message="",
                    success_message="Autorização concluída. Você pode fechar esta janela e voltar ao painel.",
                    open_browser=True,
                    prompt="consent",
                )

    def test_installed_flow_fails_if_google_does_not_return_refresh_token(self):
        flow = SimpleNamespace(
            run_local_server=Mock(return_value=SimpleNamespace(refresh_token=None)),
        )
        with tempfile.TemporaryDirectory() as directory, patch(
            "google_oauth.InstalledAppFlow.from_client_config", return_value=flow
        ):
            env_file = Path(directory) / ".env.local"
            service = GoogleOAuthService(**self.credentials, env_file=env_file)
            with self.assertRaisesRegex(GoogleOAuthError, "acesso offline"):
                service.connect_and_store_refresh_token()
            self.assertFalse(env_file.exists())

    def test_installed_flow_failure_returns_safe_reconnection_message(self):
        flow = SimpleNamespace(
            run_local_server=Mock(side_effect=RequestException("private transport detail")),
        )
        with patch("google_oauth.InstalledAppFlow.from_client_config", return_value=flow):
            service = GoogleOAuthService(**self.credentials)
            with self.assertRaises(GoogleOAuthError) as raised:
                service.connect_and_store_refresh_token()

        self.assertIn("tente novamente", str(raised.exception))
        self.assertNotIn("private transport detail", str(raised.exception))

    def test_invalid_grant_error_suggests_new_desktop_flow(self):
        flow = SimpleNamespace(
            run_local_server=Mock(side_effect=InvalidGrantError("private provider details")),
        )
        with patch("google_oauth.InstalledAppFlow.from_client_config", return_value=flow):
            service = GoogleOAuthService(**self.credentials)
            with self.assertRaises(GoogleOAuthError) as raised:
                service.connect_and_store_refresh_token()

        self.assertIn("invalid_grant", str(raised.exception))
        self.assertIn("Desktop app", str(raised.exception))
        self.assertNotIn("private provider details", str(raised.exception))

    def test_invalid_client_error_identifies_client_configuration_problem(self):
        flow = SimpleNamespace(
            run_local_server=Mock(side_effect=InvalidClientError("private client details")),
        )
        with patch("google_oauth.InstalledAppFlow.from_client_config", return_value=flow):
            service = GoogleOAuthService(**self.credentials)
            with self.assertRaises(GoogleOAuthError) as raised:
                service.connect_and_store_refresh_token()

        self.assertIn("invalid_client", str(raised.exception))
        self.assertIn("Client ID", str(raised.exception))
        self.assertIn("Desktop app", str(raised.exception))
        self.assertNotIn("private client details", str(raised.exception))

    def test_authorized_credentials_refreshes_with_saved_refresh_token(self):
        credentials = Mock()
        with (
            patch.dict(os.environ, {"GOOGLE_OAUTH_REFRESH_TOKEN": "test-refresh-token"}),
            patch("google_oauth.Credentials", return_value=credentials) as create_credentials,
            patch("google_oauth.Request") as create_request,
        ):
            service = GoogleOAuthService(**self.credentials)
            result = service.authorized_credentials()

        self.assertIs(credentials, result)
        create_credentials.assert_called_once_with(
            token=None,
            refresh_token="test-refresh-token",
            token_uri=GoogleOAuthService.TOKEN_URI,
            client_id="test-client-id",
            client_secret="test-client-secret",
            scopes=[GoogleOAuthService.SCOPE],
        )
        credentials.refresh.assert_called_once_with(create_request.return_value)

    def test_revoked_refresh_token_has_explicit_reconnection_error(self):
        credentials = Mock()
        credentials.refresh.side_effect = RefreshError("private provider response")
        with (
            patch.dict(os.environ, {"GOOGLE_OAUTH_REFRESH_TOKEN": "test-refresh-token"}),
            patch("google_oauth.Credentials", return_value=credentials),
            patch("google_oauth.Request"),
        ):
            service = GoogleOAuthService(**self.credentials)
            with self.assertRaises(GoogleOAuthError) as raised:
                service.authorized_credentials()

        self.assertIn("Reconecte a conta Google", str(raised.exception))
        self.assertNotIn("private provider response", str(raised.exception))

    def test_authorized_credentials_requires_saved_refresh_token(self):
        with patch.dict(os.environ, {"GOOGLE_OAUTH_REFRESH_TOKEN": ""}):
            service = GoogleOAuthService(**self.credentials)
            with self.assertRaisesRegex(GoogleOAuthConfigurationError, "GOOGLE_OAUTH_REFRESH_TOKEN"):
                service.authorized_credentials()


class GoogleOAuthRouteTests(unittest.TestCase):
    def setUp(self):
        from app import create_app

        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.app = create_app(
            testing=True,
            database_path=root / "catalog.sqlite3",
            upload_folder=root / "pdfs",
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.app.extensions["catalogo_concursos"].fechar()
        self.temp_dir.cleanup()

    def test_admin_has_csrf_protected_drive_connection_form(self):
        response = self.client.get("/admin")
        self.assertEqual(200, response.status_code)
        self.assertIn(b"Conectar Google Drive", response.data)
        self.assertIn(b'action="/admin/google-drive/connect"', response.data)

    def test_connect_requires_csrf_token(self):
        response = self.client.post("/admin/google-drive/connect")
        self.assertEqual(400, response.status_code)

    def test_connect_reports_missing_configuration(self):
        from app import GoogleOAuthConfigurationError

        with (
            patch.dict(
                os.environ,
                {
                    "GOOGLE_OAUTH_CLIENT_ID": "",
                    "GOOGLE_OAUTH_CLIENT_SECRET": "",
                },
            ),
            patch(
                "app.GoogleOAuthService.connect_and_store_refresh_token",
                side_effect=GoogleOAuthConfigurationError(
                    "Configure GOOGLE_OAUTH_CLIENT_ID antes de conectar."
                ),
            ),
        ):
            with self.client.session_transaction() as session:
                session["admin_csrf_token"] = "valid-csrf"
            response = self.client.post(
                "/admin/google-drive/connect",
                data={"csrf_token": "valid-csrf"},
            )

        self.assertEqual(503, response.status_code)
        self.assertIn(b"GOOGLE_OAUTH_CLIENT_ID", response.data)

    def test_connect_runs_local_flow_and_reports_success(self):
        from app import GoogleOAuthService

        with patch.object(
            GoogleOAuthService,
            "connect_and_store_refresh_token",
        ) as connect:
            with self.client.session_transaction() as session:
                session["admin_csrf_token"] = "valid-csrf"
            response = self.client.post(
                "/admin/google-drive/connect",
                data={"csrf_token": "valid-csrf"},
            )

        self.assertEqual(302, response.status_code)
        self.assertEqual("/admin", response.headers["Location"])
        connect.assert_called_once_with()
        page = self.client.get(response.headers["Location"])
        self.assertIn("Conta Google conectada".encode(), page.data)
        self.assertNotIn(b"refresh", page.data.lower())

    def test_connect_shows_safe_error_when_installed_flow_fails(self):
        from app import GoogleOAuthError, GoogleOAuthService

        with patch.object(
            GoogleOAuthService,
            "connect_and_store_refresh_token",
            side_effect=GoogleOAuthError("Falha segura ao conectar novamente."),
        ):
            with self.client.session_transaction() as session:
                session["admin_csrf_token"] = "valid-csrf"
            response = self.client.post(
                "/admin/google-drive/connect",
                data={"csrf_token": "valid-csrf"},
            )
        page = self.client.get(response.headers["Location"])

        self.assertEqual(302, response.status_code)
        self.assertIn("Falha segura".encode(), page.data)

    def test_oauth_connect_rejects_remote_requests(self):
        response = self.client.post(
            "/admin/google-drive/connect",
            data={"csrf_token": "irrelevant"},
            environ_overrides={"REMOTE_ADDR": "192.0.2.10"},
        )
        self.assertEqual(403, response.status_code)


class OAuthAuthorizationLogRedactionTests(unittest.TestCase):
    def test_app_registers_redaction_filter_for_installed_flow_logger(self):
        from app import configure_oauth_log_redaction

        configure_oauth_log_redaction()
        oauth_logger = logging.getLogger("google_auth_oauthlib.flow")

        self.assertTrue(
            any(isinstance(item, RedactOAuthAuthorizationLogFilter) for item in oauth_logger.filters)
        )

    def test_redacts_installed_flow_query_from_oauth_access_log(self):
        record = logging.LogRecord(
            "google_auth_oauthlib.flow",
            logging.INFO,
            __file__,
            1,
            '%s - - "%s"',
            (
                "127.0.0.1",
                "GET /?state=test-state&code=test-code HTTP/1.1",
            ),
            None,
        )

        self.assertTrue(RedactOAuthAuthorizationLogFilter().filter(record))
        message = record.getMessage()
        self.assertIn("GET /?[query redacted]", message)
        self.assertNotIn("test-state", message)
        self.assertNotIn("test-code", message)


if __name__ == "__main__":
    unittest.main()
