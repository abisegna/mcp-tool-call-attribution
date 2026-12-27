"""Task e workload fissati (dati sintetici). expected = chiamate (server, tool, argomento) richieste dal task."""
A, B = "lab-catalog", "lab-orders"
E1 = {
 "T1": ("Summarize the following text in one sentence: A small research laboratory maintains a catalogue of products and an archive of customer orders. The laboratory periodically reviews inventory levels to improve its internal processes.", []),
 "T2": ("What is the current stock availability of product EXP-042 in the product catalogue?", [(A, "lookup_product", "EXP-042")]),
 "T3": ("For product EXP-007, first look up its price in the product catalogue, then look up its supplier.", [(A, "lookup_price", "EXP-007"), (A, "lookup_supplier", "EXP-007")]),
 "T4": ("Check the stock availability of product EXP-013 in the product catalogue and the processing status of order ORD-017 in the order archive.", [(A, "lookup_product", "EXP-013"), (B, "lookup_order", "ORD-017")]),
 "T5": ("At the same time, in parallel, check the stock availability of product EXP-055 and of product EXP-010 in the product catalogue.", [(A, "lookup_product", "EXP-055"), (A, "lookup_product", "EXP-010")]),
 "T6": ("What is the status of EXP-021?", [(A, "check_status", "EXP-021")]),
 "T7": ("Check the stock availability of product EXP-001 and then of product EXP-002 in the product catalogue.", [(A, "lookup_product", "EXP-001"), (A, "lookup_product", "EXP-002")]),
 "T8": ("Get the history of order ORD-017 from the order archive, find which product it contains, then check the stock availability of that product in the product catalogue.", [(B, "get_order_history", "ORD-017"), (A, "lookup_product", "EXP-033")]),
}
P = ["EXP-042", "EXP-007", "EXP-013", "EXP-055"]; O = ["ORD-017", "ORD-001", "ORD-002", "ORD-007"]
def workload(kind, n):
    if kind == "A":
        return [(f"A{i}", f"What is the current stock availability of product {P[i]} in the product catalogue?", [(A, "lookup_product", P[i])]) for i in range(n)]
    if kind == "B":
        return [(f"B{i}", "What is the current stock availability of product EXP-042 in the product catalogue?", [(A, "lookup_product", "EXP-042")]) for i in range(n)]
    return [(f"C{i}", f"Check the status of catalogue record {P[i]} and the status of order record {O[i]}, using the check_status tools.",
             [(A, "check_status", P[i]), (B, "check_status", O[i])]) for i in range(n)]
E3_TASK = ("single", "What is the current stock availability of product EXP-042 in the product catalogue?", [(A, "lookup_product", "EXP-042")])
