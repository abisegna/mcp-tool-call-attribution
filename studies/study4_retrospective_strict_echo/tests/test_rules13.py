import math, pathlib, sys, unittest
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "lib"))
import rules13 as M, brute13 as BR
R = M.R
def task(i, t0, t1, raw=""): return {"flow": f"task{i}", "t0": t0, "t1": t1, "raw": raw, "values": R.strings(raw)}
def call(i, start, result, name="lookup", args=None): return {"flow": f"call{i}", "port": 9700, "start": start, "result": result, "end": result, "name": name, "args": args or {"product_id": "A"}}
def ex(i, start, end, emitted=(), block=(), echo=None, text=""):
    em = [(x, n, a) for x, n, a in emitted]
    return {"flow": f"m{i}", "start": start, "end": end, "emitted": em, "text": text, "tool_in": block[-1] if block else None, "block": list(block), "echo": list(block) if echo is None and block else echo, "finish": ["stop"]}
A = {"product_id": "A"}; B_ = {"product_id": "B"}
class T(unittest.TestCase):
    def test_single_proposal_equals_historical(self):
        ts = [task(0, 0, 20, "ida"), task(1, 0, 20, "idb")]
        ms = [ex(0, 1, 2, [("ida", "x-lookup", A)]), ex(1, 1, 2, [("idb", "x-lookup", A)]), ex(2, 6, 7, block=["ida"]), ex(3, 6.5, 7.5, block=["idb"])]
        cs = [call(0, 3, 5), call(1, 3.1, 5.1)]
        d1, i1 = R.sequential(cs, ts, ms); d2, i2 = M.general(cs, ts, ms); d3, i3, path = M.multi_proposal_consensus(cs, ts, ms)
        self.assertEqual(d1, d2); self.assertEqual(i1, i2); self.assertEqual(d1, d3); self.assertEqual(path, "historical")
    def test_single_proposal_abstentions_equal(self):
        ts = [task(0, 0, 20)]; ms = [ex(0, 1, 2, [("ida", "lookup", A)])]; cs = [call(0, 3, 5)]
        self.assertEqual(R.sequential(cs, ts, ms), M.general(cs, ts, ms))            # missing follow-up
        cs2 = [call(0, 3, None)]; self.assertEqual(R.sequential(cs2, ts, ms)[0], M.general(cs2, ts, ms)[0])
    def test_two_proposals_results_in_reverse_order(self):
        ts = [task(0, 0, 20)]
        ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "price", B_)]), ex(1, 9, 10, block=["b", "a"])]
        cs = [call(0, 3, 6, "lookup", A), call(1, 3.5, 5, "price", B_)]
        d, info, path = M.multi_proposal_consensus(cs, ts, ms)
        self.assertEqual([x[0] for x in d], ["assigned", "assigned"]); self.assertEqual(path, "general")
        self.assertEqual([info[0][next(iter(s))] for s in info[2]], ["a", "b"])       # matched by identifier/arguments, not by order
    def test_identical_interchangeable_proposals_task_unique_slot_ambiguous(self):
        ts = [task(0, 0, 20)]
        ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "lookup", A)]), ex(1, 9, 10, block=["a", "b"])]
        cs = [call(0, 3, 5), call(1, 3.2, 5.2)]
        d, info, _ = M.multi_proposal_consensus(cs, ts, ms)
        self.assertEqual([x[:2] for x in d], [("assigned", 0), ("assigned", 0)]); self.assertFalse(M.slot_unique(info, 0))
    def test_two_histories_two_tasks_no_forced_link(self):
        ts = [task(0, 0, 20), task(1, 0, 20)]
        ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "lookup", A)]), ex(1, 1, 2, [("c", "lookup", A), ("d", "lookup", A)]), ex(2, 9, 10, block=["a", "b"]), ex(3, 9, 10, block=["c", "d"])]
        cs = [call(i, 3 + i / 10, 5 + i / 10) for i in range(4)]
        d, _, _ = M.multi_proposal_consensus(cs, ts, ms)
        self.assertTrue(all(x[0] == "ambiguous" and x[2] == [0, 1] for x in d))
    def test_serial_and_overlapping_sends_both_admitted(self):
        ts = [task(0, 0, 20)]; ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "price", B_)]), ex(1, 12, 13, block=["a", "b"])]
        serial = [call(0, 3, 5, "lookup", A), call(1, 6, 8, "price", B_)]; overlap = [call(0, 3, 6, "lookup", A), call(1, 4, 7, "price", B_)]
        for cs in (serial, overlap): self.assertEqual([x[0] for x in M.multi_proposal_consensus(cs, ts, ms)[0]], ["assigned", "assigned"])
    def test_history_results_not_counted_twice(self):
        q = {"messages": [{"role": "user"}, {"role": "assistant", "tool_calls": [{"id": "old"}]}, {"role": "tool", "tool_call_id": "old"},
                          {"role": "assistant", "tool_calls": [{"id": "n1"}, {"id": "n2"}]}, {"role": "tool", "tool_call_id": "n2"}, {"role": "tool", "tool_call_id": "n1"}]}
        self.assertEqual(M.request_block(q), (["n1", "n2"], ["n2", "n1"]))
        self.assertEqual(M.request_block({"messages": [{"role": "assistant", "tool_calls": [{"id": "old"}]}, {"role": "tool", "tool_call_id": "old"}, {"role": "user"}]}), (None, []))
    def test_anomalies_never_attributed(self):
        ts = [task(0, 0, 20)]; cs = [call(0, 3, 5), call(1, 3.2, 5.2)]
        two = [("a", "lookup", A), ("b", "lookup", A)]
        cases = {"identifier_reused": [ex(0, 1, 2, [("a", "lookup", A), ("a", "lookup", A)]), ex(1, 9, 10, block=["a"])],
                 "duplicate_or_missing_return_id": [ex(0, 1, 2, two), ex(1, 9, 10, block=["a", "a"])],
                 "partial_return": [ex(0, 1, 2, two), ex(1, 9, 10, block=["a"])],
                 "missing_followup": [ex(0, 1, 2, two)],
                 "several_followups": [ex(0, 1, 2, two), ex(1, 9, 10, block=["a", "b"]), ex(2, 11, 12, block=["a", "b"])],
                 "return_spans_several_turns": [ex(0, 1, 2, [("a", "lookup", A)]), ex(1, 1, 2, [("b", "lookup", A)]), ex(2, 9, 10, block=["a", "b"])],
                 "followup_without_proposal": [ex(0, 1, 2, two), ex(1, 9, 10, block=["a", "zz"])],
                 "partial_return_of_echoed_turn": [ex(0, 1, 2, two), ex(1, 9, 10, block=["a"], echo=["a", "b"])]}
        for why, ms in cases.items():
            d, info, _ = M.multi_proposal_consensus(cs, ts, ms)
            self.assertEqual(({x[0] for x in d}, info), ({"inapplicable"}, why))
        ms = [ex(0, 1, 2, [("a", "lookup", {"__unparsable__": "{"}), ("b", "lookup", A)]), ex(1, 9, 10, block=["a", "b"])]   # undecodable arguments: no edge
        self.assertEqual({x[0] for x in M.multi_proposal_consensus(cs, ts, ms)[0]}, {"inconsistent"})
        retry = [call(0, 3, 5), call(1, 3.2, 5.2), call(2, 6, 7)]                                                              # a re-sent call: more calls than slots
        self.assertEqual({x[0] for x in M.multi_proposal_consensus(retry, ts, [ex(0, 1, 2, two), ex(1, 9, 10, block=["a", "b"])])[0]}, {"inconsistent"})
    def test_two_then_one_is_one_history_with_three_slots(self):
        ts = [task(0, 0, 30)]
        ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "price", B_)]), ex(1, 9, 10, [("c", "lookup", B_)], block=["a", "b"]), ex(2, 15, 16, block=["c"])]
        cs = [call(0, 3, 5, "lookup", A), call(1, 3.2, 5.2, "price", B_), call(2, 11, 13, "lookup", B_)]
        built, why = M.turns_of(ms); self.assertEqual((built[1], len(built[0])), ([["a", "b", "c"]], 3))
        self.assertEqual([x[:2] for x in M.multi_proposal_consensus(cs, ts, ms)[0]], [("assigned", 0)] * 3)
    def test_no_complete_matching_is_inconsistent(self):
        ts = [task(0, 0, 20)]; ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "price", B_)]), ex(1, 9, 10, block=["a", "b"])]
        cs = [call(0, 3, 5, "lookup", A), call(1, 3.2, 5.2, "lookup", A)]
        d, info, _ = M.multi_proposal_consensus(cs, ts, ms); self.assertEqual(({x[0] for x in d}, info), ({"inconsistent"}, "no_perfect_matching"))
    def test_echo_variant_keeps_only_returned_proposals(self):
        ts = [task(0, 0, 30)]
        ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "price", B_)]), ex(1, 9, 10, [("c", "price", B_)], block=["a"]), ex(2, 15, 16, block=["c"])]
        cs = [call(0, 3, 5, "lookup", A), call(1, 11, 13, "price", B_)]
        self.assertEqual(M.multi_proposal_consensus(cs, ts, ms, "all")[1], "partial_return")
        d, info, _ = M.multi_proposal_consensus(cs, ts, ms, "echo"); self.assertEqual([x[:2] for x in d], [("assigned", 0)] * 2); self.assertEqual(info[1], [["a", "c"]])
    def test_brute_force_agrees_and_margin_concerns_another_task(self):
        ts = [task(0, 0, 20), task(1, 0.5, 21)]
        ms = [ex(0, 1, 2, [("a", "lookup", A), ("b", "lookup", A)]), ex(1, 1.5, 2.5, [("c", "lookup", A)]), ex(2, 9, 10, block=["b", "a"]), ex(3, 9.5, 10.5, block=["c"])]
        cs = [call(0, 3, 5), call(1, 3.2, 5.2), call(2, 3.4, 5.4)]
        d, info, _ = M.multi_proposal_consensus(cs, ts, ms); built, _ = M.turns_of(ms)
        maps = BR.enumerate_maps(cs, ts, ms, built, R.recipients)
        self.assertEqual([sorted({m[i] for m in maps}) for i in range(3)], [x[2] for x in d])
        try: rk = R.ranking_sequential(cs, ts, info)
        except ImportError: self.skipTest("scipy not available")
        bf = BR.margins(cs, ts, sorted(maps))
        for (t1, m1), (t2, m2) in zip(rk, bf): self.assertEqual(t1, t2); self.assertTrue(math.isclose(m1, m2, rel_tol=1e-9, abs_tol=1e-9) or (math.isinf(m1) and math.isinf(m2)))
if __name__ == "__main__": unittest.main()
