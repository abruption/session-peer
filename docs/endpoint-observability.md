# Endpoint diagnostics (operator opt-in)

Set `SESSION_PEER_ENDPOINT_DIAGNOSTICS=1` only for a bounded diagnostic
process. It is off by default and does not change timeout, retry, admission,
pairing, certificate verification, native dispatch or failure-return policies.

The `session_peer_relay.endpoint_observation` logger emits
`endpoint_observation` JSON. A fresh diagnostic UUID is added to each observed
Relay WebSocket request and can be joined to the existing server diagnostic
ID, pair ID and both CF-Rays. Roles become client/receiver when the endpoint
TLS channel is constructed; earlier records may say unknown.

Events identify WebSocket open, Relay attach, both endpoint TLS handshakes,
raw encrypted frame receive/send completion, receiver read/dispatch/reply,
sender readiness and closure. Exceptions are fixed categories, never exception
strings. Payloads, certificates, fingerprints, keys, cookies, bearer tokens,
request bodies and peer identifiers are not logged. Ciphertext frame sizes,
timestamps, random diagnostic IDs, validated CF-Ray and TCP addresses/ports
are logged; keep output private and limit its retention.

For Darwin, TCP snapshots use the public `TCP_CONNECTION_INFO` structure:
RTT/RTO, send-buffer bytes, transmitted/received bytes and retransmit counters.
Other systems still record endpoint stages and socket tuples; unsupported TCP
fields are explicitly unavailable, not zero. Sample every second for up to
180 seconds per connection, with a total cap of 512 records per observation.
The cap can omit later records and is not proof of successful completion.
KR Linux can be observed separately with bounded, read-only `ss -tin` samples.

Neither a WebSocket send completion nor a TLS success on one endpoint proves
peer application consumption. Encrypted frame boundaries are not interpreted
as specific TLS messages. Normal close1000 can follow a caught receiver error.

To preserve an ongoing soak, do not inject this into its live processes or
replace its receivers. Use a subsequent bounded run with immutable source
hashes, the same existing endpoint identities/policies, and no overlapping
receiver ownership. Retain the original soak's terminal results separately.
