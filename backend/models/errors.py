"""Erreurs métier levées lors d'une réservation (Schedule.book).

Le domaine ne connaît pas HTTP : c'est routes/errors.py qui traduit chaque erreur en code de statut.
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


class BookingConflictError(BookingError):
    """Une autre réservation est en train d'écrire sur ce quart ou cet agent : on échoue tout de suite
    (le client peut réessayer) au lieu d'attendre ou de risquer une double réservation."""
