"""Erreurs métier publiques, sans détail technique sensible."""


class MaintiDocError(Exception):
    status_code = 400


class Unavailable(MaintiDocError):
    status_code = 503


class Forbidden(MaintiDocError):
    status_code = 403


class NotFound(MaintiDocError):
    status_code = 404
