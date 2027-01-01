# Relay v1 · Experimental shared vocabulary

This Python research prototype moves known categorical results between cooperating tools. Model prompts use a separate presentation. It ships only in the research checkout. It has no authority to edit a file, submit a job or approve an action.

## Trust and ordering

- Use one synchronous receiver per private, ordered channel. A trusted host allocates a stream ID and revision and binds each sequence to an ordered inventory of site or job IDs. The receiver must know the next sequence, count and revision independently. Never reuse a stream for another inventory. IDs and their order are outside the payload and must already be held by the host. A different inventory of the same size is not detectable from a frame alone.
- The host alone advances the revision. It must increase and clears the current menu. Eviction forgets menu contents but retains their fingerprint. A replay, a gap or an unapproved revision fails. Stop and open a new stream before counter overflow. This in-memory demo does not persist a high-water mark across restarts.
- The channel must authenticate peers and protect data independently. CRC32 checks are for accidental corruption and menu drift. They are not proof of origin, freshness, correctness or collision freedom. Every receiver trusts the first matching menu supplied by the active channel. No credentials or code execution belong in messages.

## Application frames

One complete compact JSON array per message, UTF-8 without a BOM. Use the [reference serializer](../../glyphwire/_json.py) with no whitespace between fields. Preserve insertion order. Reject duplicate keys, non-canonical representations, invalid types and trailing data. The frame has nine fields.

```text
[1, stream, revision, sequence, count, mode, menuID, payload, checksum]
```

The first four integer fields after the version identify the transaction. Stream, revision, sequence, menu ID and checksum use integers from 0 to 4,294,967,295. Count is 0 to 256. Boolean and float substitutes are invalid. The checksum is the unsigned zlib CRC32 of the compact UTF-8 JSON array containing the first eight fields. No frame exceeds 256 KiB. Labels are exact nonempty UTF-8 strings of at most 128 bytes, without Unicode normalization.

| Mode | Payload | Needs a cached menu? |
|---|---|---|
| L | Ordered label array | No |
| G | Object mapping labels to disjoint nonempty lists of one-based positions covering the inventory | No |
| X | Array containing count, most frequent label and a map of exceptions to positions. First observed breaks ties. Empty uses null and an empty map. | No |
| P | Array containing a local palette in descending frequency order and a decimal index string. First observed breaks ties. | No |
| F | Concatenated decimal digits, one zero-padded index per slot. Width is the length of the largest legal index at that slot. | Yes |
| M | Canonical decimal string encoding all zero-based indexes in mixed radix | Yes |
| ? | Null, requesting the one missing menu | Control |
| V | Array of ordered menus | Control |

For F and M, use a single menu shared by every slot or a menu per position. Each menu contains 1–64 distinct labels. Menu ID is the unsigned CRC32 of the compact UTF-8 JSON array of menus. Data frames that need no external vocabulary use zero. For mixed radix, begin at zero. At each slot multiply the accumulator by the menu size, then add the index. Decode with quotient and remainder in reverse slot order. Reject leading zeros except the string `0`, non-ASCII digits and values at least the product of menu sizes. P uses the same rule with a local alphabet of at most 64 distinct labels. Empty P is `[[],"0"]`. Empty M is `"0"` and empty F is `""`.

On a miss the receiver issues one ? frame for the same transaction and menu ID. The producer validates the request before returning a V frame. Retain the pending data locally. Check the response identity, menu structure, fingerprint and payload before publishing any result or changing state. Successful delivery advances the sequence exactly once. Reject missing responses, unsupported modes, mismatches and reentrant use. On failure leave receiver state unchanged. A caller may explicitly retry a failed transaction, with no automatic model retry or guessed value. The implementation has no asynchronous queue or concurrent-session multiplexing.

## Model boundary

A tool decodes first. In the primary trial it renders the same rows as explicit pairs, complete groups or a default with exceptions. Model row numbers must be a strictly increasing JSON integer list inside the inventory. In the group trial only whole-group questions qualify. A local set of names or letters maps to the original members and recovers their sorted positions. Duplicate or unknown keys fail. An empty set is `[]` for names and `-` for letters. Position-dependent requests need the full inventory. Never infer eligibility from an arbitrary model assertion.

The optional [typed guard](../../bench/relay/guard.py) binds a specific snapshot, request and presentation to a one-use host callback. The host must route replies to their originating callback. The guard independently derives the expected set and releases only those source IDs on a match. Even a bad reply consumes its callback. Hosts that already have an authorized typed rule can skip the model and compute the answer. The live scores always grade uncorrected model output.

## Small example

```python
from bench.relay.wire import Catalog, Ticket, Receiver, exchange

vocabulary = Catalog((("success", "failure", "skipped"),))
receiver = Receiver(stream=5, revision=1)
labels = ("success", "failure", "skipped")
for sequence in range(2):
    ticket = Ticket(5, 1, sequence, len(labels))
    restored, messages = exchange(receiver, ticket, labels, "M", vocabulary)
    assert restored == labels
    print(len(messages))  # 3 on a miss, then 1
```

The first message carries the decimal index `5` for digits 0, 1 and 2 in base 3. Local arithmetic is exact. A different valid index still denotes a different valid answer. The receiver must not treat correct decoding as evidence that the producer chose the right label.
