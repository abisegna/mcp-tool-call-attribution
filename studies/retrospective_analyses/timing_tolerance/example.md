# Anonymised example: a wider tolerance admits a second reconstruction (Study 6, AnythingLLM, two concurrent requests)

Times in seconds from the first client request; identifiers renamed; no payload.

- client request R1 (owner at 50 ms): sent 0.001, response ends 124.594
- client request R2 (added at 200 ms): sent 0.000, response ends 124.716
- tool call c: sent 40.235, result readable 42.250
- response of R2 ends +0.122 s relative to the response of R1

At 50 ms a model history must end no later than 0.050 s after the response of its recipient. The history that ends with the later response cannot belong to the request whose response ended earlier, so the two histories can be assigned to the two requests in one way only and c has one possible owner.
At 200 ms a history may end up to 0.200 s after the response of its recipient. The two responses end 0.122 s apart, so the later history now also fits the earlier request: exchanging the two histories gives a second complete reconstruction and strict consensus reports c as ambiguous.
No event moved and no group changed; only the admissible interval widened.
