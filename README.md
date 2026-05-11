The support team receives customer tickets from multiple channels — all of them land in a single JSON log file. Right now, support staff are manually reading every ticket and deciding where it goes. It's slow, error-prone, and not scaling.
The goal is to build a Python script that reads the raw ticket data, assigns each ticket a priority level, routes it to the correct support queue, and outputs the processed results. 
I structured the solution around a `TicketProcessor` class so the main responsibilities stay separate: validating tickets, assigning priority, mapping priority to a queue, and loading ticket data from JSON. I also kept processing separate from printing, so the core routing logic can be tested without depending on console output. This made the script easier to reason about and easier to verify with small executable tests.

For prioritization, I used the rule order exactly as given in the challenge:

* premium customer → `HIGH`
* keyword match in subject or description → `HIGH`
* non-empty description → `MEDIUM`
* no description → `LOW`

The keyword check uses two simple layers: direct matching for multi-word phrases like `"can not"` / `"cannot"`, and token-based matching for single-word keywords after lowercasing and stripping punctuation. I chose this approach because it improves basic robustness without adding regex-heavy logic or external libraries. The trade-off is that it handles common wording variations well enough for a proof of concept, but it is not a full natural-language matching system.

I also added lightweight validation and safe defaults for optional fields. Required identifiers are checked before processing, while missing or `null` text fields fall back to empty strings so the script can continue routing instead of failing on simple malformed input. For testing, I included a few focused executable checks: happy path, missing description, unknown customer tier, `null` description, and a small end-to-end file loading test.

The hardest part was deciding how much robustness to add without overengineering. With more time, I would make the keyword rules configurable, improve handling for duplicate or near-duplicate tickets from the same customer, and move the tests into a separate test file.

I have also added a mock json file to test if the script correctly loads and processes the file.

To run the file enter following commands
For inline tests
python3 ticket_router.py OR python3 ticket_router.py --test
For json file test
python3 ticket_router.py tickets.json
