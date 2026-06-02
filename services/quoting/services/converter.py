from decimal import ROUND_HALF_UP, Decimal

from services.quoting.services.matcher import MatchResult


class ConversionResult:
    def __init__(
        self,
        cantidad: float,
        unidad: str,
        desglose: dict | None = None,
    ):
        self.cantidad = cantidad
        self.unidad = unidad
        self.desglose = desglose

    def to_dict(self) -> dict:
        return {
            "cantidad": self.cantidad,
            "unidad": self.unidad,
            "desglose": self.desglose,
        }


class UnitConverter:
    UNIT_MAP = {
        "BOLSON": "BOLSÓN", "BOLSONES": "BOLSÓN",
        "BOLSÓN": "BOLSÓN", "BOLSÓNES": "BOLSÓN",
        "BOLSITA": "BOLSITA", "BOLSITAS": "BOLSITA",
        "PAQUETE": "PAQUETE", "PAQUETES": "PAQUETE",
        "CAJA": "CAJA", "CAJAS": "CAJA",
        "CAJÓN": "CAJA", "CAJONES": "CAJA",
        "UNIDAD": "UNIDAD", "UNIDADES": "UNIDAD",
        "METRO": "METRO", "METROS": "METRO",
        "TOTAL": "TOTAL", "TOTALES": "TOTAL",
    }

    def _normalize_unit(self, unit: str) -> str:
        return self.UNIT_MAP.get(unit.upper().strip(), "UNIDAD")

    def convert(
        self,
        qty: int,
        unit: str,
        product_info: MatchResult | None,
    ) -> ConversionResult:
        unit = self._normalize_unit(unit)
        qty_per_pouch = (product_info.cantidad_bolsita or 0) if product_info else 0
        qty_per_bulk = (product_info.cantidad_bolson or 0) if product_info else 0

        if unit == "BOLSITA":
            if qty_per_pouch > 0:
                return ConversionResult(
                    cantidad=qty * qty_per_pouch,
                    unidad="UNIDAD",
                    desglose={"bolsitas": qty, "por_bolsita": qty_per_pouch},
                )
            return ConversionResult(cantidad=float(qty), unidad="UNIDAD")

        if unit == "BOLSÓN":
            if qty_per_bulk > 0:
                return ConversionResult(
                    cantidad=qty * qty_per_bulk,
                    unidad="UNIDAD",
                    desglose={"bolsones": qty, "por_bolson": qty_per_bulk},
                )
            return ConversionResult(cantidad=float(qty), unidad="UNIDAD")

        if unit == "PAQUETE":
            bulk = qty_per_bulk or qty_per_pouch or 1
            return ConversionResult(
                cantidad=qty * bulk,
                unidad="UNIDAD",
                desglose={"paquetes": qty, "por_paquete": bulk},
            )

        if unit == "CAJA":
            if qty_per_bulk > 0:
                return ConversionResult(
                    cantidad=qty * qty_per_bulk,
                    unidad="UNIDAD",
                    desglose={"cajas": qty, "por_caja": qty_per_bulk},
                )
            return ConversionResult(cantidad=float(qty), unidad="UNIDAD")

        if unit == "TOTAL":
            total = float(qty)
            if qty_per_bulk > 0 or qty_per_pouch > 0:
                bulk_qty = qty_per_bulk or 1
                pouch_qty = qty_per_pouch or 1
                bolsones = total // bulk_qty
                resto = total % bulk_qty
                bolsitas = resto / pouch_qty if pouch_qty > 0 else 0
                return ConversionResult(
                    cantidad=total,
                    unidad="UNIDAD",
                    desglose={
                        "total": total,
                        "bolsones": int(bolsones),
                        "bolsitas": int(bolsitas) if bolsitas == int(bolsitas) else bolsitas,
                    },
                )
            return ConversionResult(cantidad=total, unidad="UNIDAD")

        return ConversionResult(cantidad=float(qty), unidad=unit)

    def calculate_price(self, qty: float, unit_price: float | None) -> float | None:
        if unit_price is None:
            return None
        total = Decimal(str(qty)) * Decimal(str(unit_price))
        return float(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
