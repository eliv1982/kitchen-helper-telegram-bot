"""The Garden module of House Helper (GF-02 / GF-03 foundation only).

Garden is a domain of its own beside Kitchen: it owns its provider seam
(house_helper.garden.provider) and must not import Kitchen's chat backend, prompts,
provider configuration or the Telegram transport. This package contains no Garden
business logic, persistence model, migration or live provider adapter yet.
"""

from house_helper.garden.provider import GardenProvider

__all__ = ["GardenProvider"]
