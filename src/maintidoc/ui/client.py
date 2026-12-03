"""Transport HTTP privé et erreurs présentables ; aucun accès direct aux modèles."""

from urllib.parse import urlsplit

import httpx


class APIError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class APIClient:
    def __init__(self, base_url, token):
        parsed = urlsplit(base_url)
        if (
            parsed.scheme not in {"http", "https"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.hostname
            not in {
                "127.0.0.1",
                "localhost",
                "::1",
                "api",
            }
        ):
            raise APIError("Utilisez l'adresse locale de votre serveur MaintiDoc.")
        self.base_url, self.token = base_url.rstrip("/"), token
        self.cache = {}

    def request(self, method, path, **kwargs):
        if (
            not path.startswith("/")
            or path.startswith("//")
            or "\\" in path
            or "://" in path
            or ".." in path
        ):
            raise APIError("Ce lien de source n'est pas autorisé.")
        timeout = 600 if method == "POST" else 15
        try:
            with httpx.Client(
                base_url=self.base_url, timeout=timeout, trust_env=False, follow_redirects=False
            ) as client:
                response = client.request(
                    method,
                    path,
                    headers={
                        "Authorization": f"Bearer {self.token}",
                    },
                    **kwargs,
                )
        except httpx.TimeoutException:
            raise APIError("Le service met trop de temps à répondre. Vérifiez son état.") from None
        except httpx.HTTPError:
            raise APIError(
                "Connexion impossible. Vérifiez que FastAPI est démarré sur le port 8003."
            ) from None
        if not 200 <= response.status_code < 300:
            messages = {
                401: "Authentification requise. Vérifiez votre jeton personnel.",
                403: "Accès refusé. Votre compte ne dispose pas des droits nécessaires.",
                404: "Élément introuvable ou non autorisé pour votre compte.",
                413: "Le fichier dépasse la taille autorisée.",
                422: "Vérifiez les champs du formulaire et les formats attendus.",
                503: "Service indisponible. Consultez les paramètres et l'état du système.",
            }
            message = messages.get(response.status_code, "La requête n'a pas pu aboutir.")
            try:
                detail = response.json().get("detail")
                # Les messages métier sont contrôlés côté serveur. Pas d'HTML ni d'exception brute.
                if isinstance(detail, str) and response.status_code in {400, 503}:
                    message += " " + detail[:250]
            except (ValueError, AttributeError):
                pass
            raise APIError(message, response.status_code)
        return response

    def get(self, path):
        if path not in self.cache:
            try:
                self.cache[path] = self.request("GET", path).json()
            except ValueError:
                raise APIError(
                    "Réponse inattendue. Vérifiez l'adresse de l'API MaintiDoc."
                ) from None
        return self.cache[path]

    def post(self, path, **kwargs):
        self.cache.clear()
        try:
            return self.request("POST", path, **kwargs).json()
        except ValueError:
            raise APIError("Réponse inattendue. Vérifiez l'adresse de l'API MaintiDoc.") from None
