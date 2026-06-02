PAYMENT_DISPLAY: dict[str, str] = {
    "efectivo": "Efectivo",
    "yape_eximp": "Yape 'Eximp'",
    "bcp_eximp": "BCP 'Eximp'",
    "yape_fredy": "Yape 'Fredy'",
    "bcp_fredy": "BCP 'Fredy'",
    "yape_reyna": "Yape 'Reyna'",
    "yape_andrea": "Yape 'Andrea'",
    "flete_1": "Flete 1",
    "flete_2": "Flete 2",
    "flete_3": "Flete 3",
    "factura_1": "Factura 1",
    "factura_2": "Factura 2",
    "factura_3": "Factura 3",
    "almuerzo": "Almuerzo",
    "viaticos": "Viáticos",
    "devolucion": "Devolución",
    "prestamo": "Préstamo",
    "recarga": "Recarga",
    "deuda_pendiente": "Deuda Pendiente",
    "servicio": "Servicio",
}


def map_payments_to_columns(
    payments: list[dict], is_expense: bool
) -> dict[int, dict | None]:
    """Map each payment to its correct column based on method type.

    Income: Efectivo → Pago 1 (col 2), Yape methods → Pago 2 (col 3),
    BCP/others → Pago 3 (col 4). Expense: sequential fill.
    """
    cols: dict[int, dict | None] = {2: None, 3: None, 4: None}
    if is_expense:
        for i, p in enumerate(payments):
            if i < 3:
                cols[2 + i] = p
    else:
        efectivo = None
        yape = []
        bcp = []
        for p in payments:
            m = p.get("method", "")
            if m == "efectivo":
                efectivo = p
            elif m.startswith("yape_"):
                yape.append(p)
            elif m.startswith("bcp_"):
                bcp.append(p)
            else:
                yape.append(p)
        cols[2] = efectivo
        if yape:
            cols[3] = yape[0]
        if bcp:
            cols[4] = bcp[0]
        elif len(yape) > 1:
            cols[4] = yape[1]
    return cols
