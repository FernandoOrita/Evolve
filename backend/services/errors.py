"""Erreurs de la couche service qui ne sont pas des règles de réservation."""


class InvalidRequestError(ValueError):
    """Paramètre ou corps de requête invalide (400)."""
