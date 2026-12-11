"""Erreurs métier levées lors d'une réservation (Schedule.book).

Le domaine ne connaît pas HTTP : c'est app.py qui traduit chaque erreur en code de statut.
"""


class BookingError(Exception):
    """Réservation refusée. Rien n'a été modifié."""


class ShiftNotFoundError(BookingError):
    """Le quart n'existe pas."""


class AgentNotFoundError(BookingError):
    """L'agent n'existe pas."""


class ShiftFullError(BookingError):
    """Le quart a déjà atteint son headcount."""


class AgentUnavailableError(BookingError):
    """L'agent n'est pas disponible : qualification manquante/expirée, déjà affecté ou quart qui chevauche."""
