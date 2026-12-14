"""Services : les cas d'usage de l'API, sans HTTP ni SQL.

Une route lit la requête, appelle un service et met le résultat en forme ; le service valide la
demande et orchestre le dépôt ; le dépôt lit et écrit les données.
"""

from .availability_service import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, AvailabilityService
from .booking_service import BookingService
from .errors import InvalidRequestError

__all__ = ["DEFAULT_PAGE_SIZE", "MAX_PAGE_SIZE", "AvailabilityService", "BookingService", "InvalidRequestError"]
