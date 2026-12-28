"""Risposte sintetiche deterministiche dei dodici strumenti (uguali per Python e TypeScript)."""
def h(s, n):
    a = 0
    for c in s:
        a = (a * 31 + ord(c)) % 1000003
    return a % n
def catalog(tool, x, products):
    k = x.strip().upper()
    if tool == "lookup_product": return products.get(k, "prodotto non trovato")
    if tool == "lookup_price": return f"price of {k}: {5 + h(k, 95)} EUR"
    if tool == "lookup_supplier": return f"supplier of {k}: Lab Supplier {1 + h(k, 7)}"
    if tool == "search_products": return f"products matching {x}: EXP-001, EXP-002"
    if tool == "get_product_specs": return f"specifications of {k}: weight {1 + h(k, 9)} kg"
    return f"catalogue record {k}: active"
