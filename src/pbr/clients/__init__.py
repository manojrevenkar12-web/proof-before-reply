from pbr.clients.kontora import ADAPTER as KONTORA
from pbr.clients.lohnwerk import ADAPTER as LOHNWERK

ADAPTERS = {a.product: a for a in (KONTORA, LOHNWERK)}
