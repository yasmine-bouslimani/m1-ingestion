from datetime import date
from typing import Annotated, Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

Texte = Annotated[str, StringConstraints(min_length=1)]
Centimes = Annotated[int, Field(gt=0, le=2147483647)]


class Contrat(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True,
                              extra="ignore")


class Commande(Contrat):
    order_id: Texte
    customer_id: Texte
    product_id: Texte
    ordered_on: date
    total_cents: Centimes
    currency: Literal["EUR"]


class Produit(Contrat):
    product_id: Texte
    label: Texte
    price_cents: Centimes
    currency: Literal["EUR"]


class Client(Contrat):
    customer_id: Texte
    name: Texte
    updated_at: AwareDatetime


MODELES = {
    "api": (Commande, "order_id"),
    "csv": (Produit, "product_id"),
    "sql": (Client, "customer_id"),
}
