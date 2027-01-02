import os
from pathlib import Path
import webbrowser

from dotenv import set_key
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow, WSGITimeoutError
from oauthlib.oauth2.rfc6749.errors import InvalidClientError, InvalidGrantError, OAuth2Error
from requests.exceptions import RequestException


class GoogleOAuthConfigurationError(ValueError):
    pass


class GoogleOAuthError(RuntimeError):
    pass


class GoogleOAuthService:
    SCOPE = "https://www.googleapis.com/auth/drive.file"
    TOKEN_URI = "https://oauth2.googleapis.com/token"
    AUTH_URI = "https://accounts.google.com/o/oauth2/auth"

    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        env_file: str | Path | None = None,
    ) -> None:
        self.client_id = client_id if client_id is not None else os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
        self.client_secret = (
            client_secret if client_secret is not None else os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "")
        )
        self.env_file = Path(env_file) if env_file else Path(__file__).parent.parent / ".env.local"

    def connect_and_store_refresh_token(self) -> None:
        flow = self._create_installed_flow()
        try:
            credentials = flow.run_local_server(
                host="localhost",
                port=0,
                timeout_seconds=300,
                authorization_prompt_message="",
                success_message="Autorização concluída. Você pode fechar esta janela e voltar ao painel.",
                open_browser=True,
                prompt="consent",
            )
        except InvalidGrantError as exc:
            raise GoogleOAuthError(
                "O Google rejeitou a autorização (invalid_grant). Inicie uma conexão nova e confirme "
                "que o Client ID e o Client Secret são da mesma credencial OAuth Desktop app."
            ) from exc
        except InvalidClientError as exc:
            raise GoogleOAuthError(
                "O Google rejeitou as credenciais (invalid_client). Confira se o Client ID e o "
                "Client Secret pertencem à mesma credencial OAuth Desktop app."
            ) from exc
        except WSGITimeoutError as exc:
            raise GoogleOAuthError(
                "A autorização expirou antes de ser concluída. Inicie uma conexão nova pelo painel."
            ) from exc
        except (RequestException, GoogleAuthError) as exc:
            raise GoogleOAuthError(
                "Não foi possível concluir a autorização com o Google. Verifique a conexão e tente novamente."
            ) from exc
        except OAuth2Error as exc:
            raise GoogleOAuthError(
                "A autorização foi cancelada ou recusada pelo Google. Você pode tentar conectar novamente."
            ) from exc
        except (ValueError, webbrowser.Error, OSError) as exc:
            raise GoogleOAuthError(
                "Não foi possível iniciar o fluxo OAuth instalado. Verifique a configuração local e tente novamente."
            ) from exc

        refresh_token = credentials.refresh_token
        if not isinstance(refresh_token, str) or not refresh_token:
            raise GoogleOAuthError(
                "O Google não forneceu um token para acesso offline. Remova a autorização "
                "anterior do RB Concursos na sua Conta Google e conecte novamente."
            )

        try:
            saved, _, _ = set_key(
                str(self.env_file),
                "GOOGLE_OAUTH_REFRESH_TOKEN",
                refresh_token,
                quote_mode="always",
                encoding="utf-8",
            )
        except OSError as exc:
            raise GoogleOAuthError(
                "Não foi possível salvar o token local em .env.local. Verifique as permissões do arquivo."
            ) from exc
        if not saved:
            raise GoogleOAuthError("Não foi possível salvar o token local em .env.local.")
        os.environ["GOOGLE_OAUTH_REFRESH_TOKEN"] = refresh_token

    def authorized_credentials(self) -> Credentials:
        self._validate_client_credentials()
        refresh_token = os.getenv("GOOGLE_OAUTH_REFRESH_TOKEN", "")
        if not refresh_token:
            raise GoogleOAuthConfigurationError(
                "GOOGLE_OAUTH_REFRESH_TOKEN não está configurado. Conecte a conta Google pelo painel local."
            )

        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri=self.TOKEN_URI,
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=[self.SCOPE],
        )
        try:
            credentials.refresh(Request())
        except (GoogleAuthError, RequestException) as exc:
            raise GoogleOAuthError(
                "O token do Google foi recusado ou expirou. Reconecte a conta Google pelo painel local."
            ) from exc
        return credentials

    def _create_installed_flow(self) -> InstalledAppFlow:
        self._validate_client_credentials()
        client_config = {
            "installed": {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "auth_uri": self.AUTH_URI,
                "token_uri": self.TOKEN_URI,
                "redirect_uris": ["http://localhost"],
            }
        }
        return InstalledAppFlow.from_client_config(
            client_config,
            scopes=[self.SCOPE],
            autogenerate_code_verifier=True,
        )

    def _validate_client_credentials(self) -> None:
        missing = [
            variable
            for variable, value in (
                ("GOOGLE_OAUTH_CLIENT_ID", self.client_id),
                ("GOOGLE_OAUTH_CLIENT_SECRET", self.client_secret),
            )
            if not value
        ]
        if missing:
            raise GoogleOAuthConfigurationError(
                "Configure estas variáveis em .env.local antes de conectar: " + ", ".join(missing)
            )
