"""The Garden-owned provider injection seam (GF-02 / GF-03).

Garden does not import or reuse Kitchen's ChatBackend, OpenAI adapter or provider
settings. The web application receives an optional Garden provider adapter through
create_app(garden_provider=...) and keeps it on app.state.garden_provider; the
Garden route and this package know only about Garden.

The foundation deliberately fixes no request, response, message, media or tool
contract. Future Garden capabilities are multimodal (for example photographs of
plants, seed packets or harvest), and their exact provider interfaces will be
specified by later Garden work packages and added to this package without changing
this seam or Kitchen. The only thing an adapter exposes today is a short, non-secret
identifier for diagnostics and tests; the foundation calls no method on an injected
adapter and ships no live adapter. Tests use a synthetic offline fake that performs
no I/O of any kind.
"""

from typing import Protocol


class GardenProvider(Protocol):
    """The identity every Garden provider adapter exposes.

    This is a marker seam, not the future multimodal provider contract: no
    completion, message, image, audio or tool method is fixed here.
    """

    @property
    def provider_id(self) -> str:
        """A short, non-secret adapter identifier (never a credential)."""
        ...
