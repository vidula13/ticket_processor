# **Section A — Design Decisions**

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

---

# Section B — Edge Case Reasoning

**Edge Case 1** — *A ticket where the `description` field is entirely absent from the JSON object*

I have a variable named
***desc= (ticket.get("description") or"").lower()***
which is stored as an empty string if the description is entirely absent from the JSON object, the same result as if the field were present but empty.

*if desc.strip():*

    *return "MEDIUM"*

*return "LOW"*

I treat both "absent" and "present but empty" cases identical, in both cases customer provided no decription so the routing decision is the same. The `.strip()` call also ensures a whitespace-only description doesn't accidentally qualify as MEDIUM.
Since I am already flagging the tickets with valid description as MEDIUM all other cases are set as LOW by default

**Edge Case 2** — *A ticket where `customer_tier` is a value the priority rules don't explicitly cover*
The prioritise fuction checks customer_tier with an exact match as "premium".

***if ticket.get("customer_tier") =="premium":***

    **return"HIGH"**

Any unrecognised tier type like "enterprise" or "trial", etc will fall through without error or special handling. The first check is the customer tier check and after that point the ticket is evaluated the same way as any other standard ticket --> keyword check first then description check. This means an "enterprise" customer can still receive HIGH priority if their subject or description contains a keyword.

**Edge Case 3** — *Two tickets with the same customer_id submitted within 60 seconds of each other — what does your system do, and why?*

Two tickets with the same customer_id submitted within 60 seconds led me to three sub-cases:

As I read the case multiple times I realised there are actually 3 subcases.

1) The same customer has raised the exact same issue with exact same wordings/description/subject.
2) The customer has raised the same issue as the previous ticket but wordings are different. (same issue just differently phrased)
3) The customer raised an altogether different issue within 60 seconds.

**Hence, handling this case was out of scopre for this PoC.**
Currently, my system processes all the tickets as independent tickets and does not have a timestamp or a duplicate ticket check. So my system will assign them based on their customer tier/ keyword match/descritpion like all other tickets.

**Here's my approach to handle this case for future scope:**

So I realised my system should not only consider the customer_id but also the subject and description to classify the tickets correctly according to their priority. So, for each ticket, my system should perform a duplicate check based on the 60 seconds time window and subject/description similarity. To check for wording similarity I shall use the token overlap method. The tickets must fall within the 60-second window AND their subjects/description must score above a 0.5 similarity threshold. Only the later ticket is flagged; it still routes normally with `is_duplicate=True` set as an informational signal. The known limitation is case 2 — if a customer rephrases their subject entirely (e.g. "cannot login" vs "unable to access account"), the token overlap will be near zero and the duplicate won't be caught. Solving that properly would require semantic similarity, or an external LLM API call.

---

# **Section C — AI Usage Log**

### Interaction 1

**What you asked the AI to help with**

**Prompt:**

I’ve implemented a Python script that reads the raw ticket data, assigns each ticket a priority level, routes it to the correct support queue, and outputs the processed results.
Priority Rules

HIGH    - Ticket is from a customer_tier of "premium" OR the subject or description contains any of these keywords: "urgent", "cannot", "broken", "down", "failed"
MEDIUM    - All other tickets that have a non-empty description
LOW     - Tickets with no description (the field is absent or empty)

Routing Rules
Priority    Destination Queue
HIGH    "urgent-queue"
MEDIUM    "standard-queue"
LOW    "backlog-queue"

Example ticket

{
      "id": "T-1001",
      "customer_id": "C-4421",
      "customer_tier": "premium",
      "subject": "Cannot log in to account",
      "description": "Unable to access my account for two days. Urgent.",
      "submitted_at": "2026-03-15T09:32:00Z"
    },

I have already implemented the logic for assigning priority and routing tickets in Python. I do NOT want you to change or rewrite my logic.
I only want help formatting the final output.
Here is my current output data structure:

```
['C-4421', 'HIGH', 'urgent-queue']
[customer_id, priority, route]
```

Do the following:

1. Suggest 2–3 clean output formats I can use (e.g., pretty JSON, table-like print, structured logs)
2. Provide Python code snippets ONLY for formatting/printing, not for computing anything
3. Ensure the output clearly shows:
   * ticket id
   * customer id
   * assigned priority
   * destination queue
4. Keep it simple and readable (this is for a take-home assignment, not production UI)
5. Do NOT modify my business logic or data structure
6. Show a clean CLI-friendly table format (no external libraries unless absolutely necessary)

**What it gave you**

Option 1 — Pretty JSON (`json.dumps`)

Clean, unambiguous, easy to pipe or log.

python

```python
import json

# Inside your loop, after building result:
output ={
"ticket_id":   result[0],
"customer_id": result[1],
"priority":    result[2],
"queue":       result[3],
}
print(json.dumps(output, indent=2))
```

**Output:**

json

```json
{
"ticket_id":"T-1001",
"customer_id":"C-4421",
"priority":"HIGH",
"queue":"urgent-queue"
}
```

---

#### Option 2 — CLI Table (no external libraries)

Good for side-by-side comparison when processing multiple tickets.

python

```python
# Print this once, before your loop:
header =f"{'TICKET':<10}{'CUSTOMER':<12}{'PRIORITY':<10}{'QUEUE'}"
print(header)
print("-"*len(header))

# Inside your loop, after building result:
print(f"{result[0]:<10}{result[1]:<12}{result[2]:<10}{result[3]}")
```

**Output:**

```
TICKET     CUSTOMER     PRIORITY   QUEUE
------------------------------------------
T-1001     C-4421       HIGH       urgent-queue
T-1002     C-8810       MEDIUM     standard-queue
T-1003     C-2233       LOW        backlog-queue
```

---

#### Option 3 — Structured Log Line

One line per ticket, label=value style. Looks clean in a terminal and is grep-friendly.

python

```python
# Inside your loop, after building result:
print(f"[PROCESSED] ticket={result[0]} customer={result[1]} priority={result[2]} queue={result[3]}")
```

**Output:**

```
[PROCESSED] ticket=T-1001 customer=C-4421 priority=HIGH queue=urgent-queue
[PROCESSED] ticket=T-1002 customer=C-8810 priority=MEDIUM queue=standard-queue
[PROCESSED] ticket=T-1003 customer=C-2233 priority=LOW queue=backlog-queue
```

---

#### Which to pick for a take-home

| Format   | Best when...                                                     |
| -------- | ---------------------------------------------------------------- |
| JSON     | You want to show awareness of structured output / downstream use |
| Table    | You want readable terminal output and have multiple tickets      |
| Log line | You want to signal production awareness without over-engineering |

For a take-home, **Option 2 or 3** reads best in a README or terminal recording. **Option 1** is worth including as an alternative if the spec mentions "structured output" at all.

**What you kept, changed, or rejected — and why**
I kept option 2 the table output option because it was more readable as a terminal output for multiple tickets. Option 1 took a lot of space and Option 3 was not exactly readable looked too verbose.
I also later tweaked the output structure to align with the test cases like the following:

results= []

row_format="{:<10}{:<12}{:<10}{}"

header=row_format.format("TICKET", "CUSTOMER", "PRIORITY", "QUEUE")

print(header)

print("-"*len(header))
	................................

print(

    row_format.format(

    ticket.get("id", "UNKNOWN"),

    ticket.get("customer_id"),

    priority,

    queue,)

)

results.append( {

    "ticket_id": ticket.get("id", "UNKNOWN"),

    "customer_id": ticket.get("customer_id"),

    "priority": priority,

    "queue": queue,}

 )

---

#### Interaction 2

**What you asked the AI to help with**

**Prompt:**

Right now, I check if the subject or description contains keywords like: `"urgent", "cannot", "broken", "down", "failed"` using simple substring matching.
Problem: this approach misses variations. Example:

* Keyword: `"cannot"`
* Input text: `"can not log in"` → this does NOT match with my current logic
  I want you to help me improve keyword matching robustness, without overengineering or using heavy NLP libraries.
  Do the following:

1. Problem Analysis

* Explain why simple substring matching fails in cases like `"cannot"` vs `"can not"`
* List other similar failure patterns (e.g., casing, punctuation, spacing, minor variations)

2. Practical Solutions (No heavy libraries)
   Suggest 2–3 approaches, such as:

* Normalization (lowercasing, removing punctuation, collapsing whitespace)
* Expanding keyword list (e.g., adding `"can not"` manually)
* Regex-based matching
* Token-based matching
  For each approach:
* Pros and cons
* Complexity vs benefit

3. Recommended Approach

* Suggest the most practical solution for a take-home assignment
* Keep it simple but effective

4. Implementation (Focused)

* Provide a small Python function that improves matching
* It should plug into my existing logic easily
* Do NOT rewrite my entire codebase
  Constraints
* No external NLP libraries (no spaCy, no transformers)
* Keep performance reasonable
* Avoid overengineering

**What it gave you:**

1. Problem Analysis

Simple substring or word-set matching is brittle because it assumes the input text will exactly mirror your keyword list. It fails in several predictable ways:

**Why `"cannot"` vs `"can not"` breaks it.** Your current approach splits on whitespace and checks for exact token matches. `"can not"` tokenizes to two separate words — neither of which is `"cannot"`. The semantic meaning is identical but the token shape is different.

**Other failure patterns you'll hit:**

| Pattern              | Example Input               | Keyword                   | Why it fails                                       |
| -------------------- | --------------------------- | ------------------------- | -------------------------------------------------- |
| Spacing variation    | `"can not"`               | `"cannot"`              | Two tokens vs one                                  |
| Punctuation attached | `"broken."`,`"failed!"` | `"broken"`,`"failed"` | Token includes punctuation (your bug from earlier) |
| Hyphenation          | `"can't"`,`"won't"`     | `"cannot"`              | Contraction not in keyword set                     |
| Typos / doubling     | `"downn"`,`"urgant"`    | `"down"`,`"urgent"`   | No fuzzy tolerance                                 |
| Compound words       | `"system-down"`           | `"down"`                | Hyphen not treated as separator                    |
| Mid-word substring   | `"download"`              | `"down"`                | `"down"`appears inside an unrelated word         |

That last one is actually a bug in the opposite direction — if you ever switch to substring matching (e.g., `"down" in text`), `"download"` and `"breakdown"` would both incorrectly trigger HIGH.

---

### 2. Practical Solutions

**Option A — Normalize + Expand keyword list**

Preprocess the text aggressively (strip punctuation, collapse whitespace, lowercase), then match against an expanded keyword set that includes known variants.

```python
# Keyword set with explicit variants added
KEYWORDS = {
    "urgent",
    "cannot", "can not", "cant",          # spacing + contraction variants
    "broken",
    "down",
    "failed", "failing", "failure",        # morphological variants
}
```

Pros: Simple, predictable, zero dependencies, easy to audit. What you see is what matches.

Cons: Manual upkeep — every new variant has to be added by hand. Doesn't scale if your keyword list grows significantly.

Complexity vs benefit: **Low complexity, medium benefit.** Right for a take-home.

---

**Option B — Regex-based matching**

Define each keyword as a regex pattern rather than a plain string. Lets you express variants, optional spaces, and word boundaries in one place.

```python
import re

KEYWORD_PATTERNS = [
    r"\bcannot\b|\bcan\s+not\b|\bcan't\b",
    r"\burgent\b|\burgently\b",
    r"\bbroken\b",
    r"\bdown\b",
    r"\bfailed\b|\bfailing\b|\bfailure\b",
]
```

`\b` is a word boundary — it prevents `"download"` from matching `"down"`.

Pros: Handles spacing, contractions, and morphological variants in one pattern. Word boundaries prevent false positives from substrings. More expressive than a plain set.

Cons: Regex patterns are harder to read and maintain. Easy to introduce subtle bugs (`\b` behaves unexpectedly with punctuation at word edges unless you normalize first).

Complexity vs benefit: **Medium complexity, high benefit.** Best option overall.

---

**Option C — Normalize text fully, then token match**

Strip all punctuation and non-alphanumeric characters, collapse whitespace, lowercase everything — then match on the resulting clean string or token list.

```python
import re

def normalize(text):
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)   # punctuation → space
    text = re.sub(r"\s+", " ", text)        # collapse whitespace
    return text.strip()

# "can't log in. Urgent!" → "cant log in  urgent"
```

Pros: Solves punctuation and spacing issues in one pass. Clean tokens are reliable for exact matching.

Cons: Destroys the hyphen in `"system-down"` (which is actually useful here), but also strips apostrophes, so `"can't"` → `"cant"` which you'd need to add to your keyword set. Doesn't help with multi-token variants like `"can not"`.

Complexity vs benefit: **Low complexity, medium benefit.** Good as a pre-processing step combined with Option A or B.

---

### 3. Recommended Approach

**Option B (regex) with normalization as a pre-pass.** Normalize first (lowercase, strip punctuation), then apply regex patterns with `\b` word boundaries. This gets you:

* Punctuation handled at the normalization step (no `"broken."` leaking through)
* Spacing variants and contractions handled by the pattern
* Word boundaries preventing false positives like `"download"`

For a take-home, this is the sweet spot — it's clearly intentional, handles the obvious failure modes, and doesn't require external libraries.

---

### 4. Implementation

Drop-in function that plugs directly into your existing `prioritise` method:

```python
import re

# Each entry handles a keyword and its known variants.
# \b = word boundary: prevents "down" matching "download".
KEYWORD_PATTERNS = [
    re.compile(r"\bcannot\b|\bcan\s+not\b|\bcan't\b"),
    re.compile(r"\burgent\b|\burgently\b"),
    re.compile(r"\bbroken\b"),
    re.compile(r"\bdown\b"),
    re.compile(r"\bfailed\b|\bfailing\b|\bfailure\b"),
]

def normalize(text: str) -> str:
    """Lowercase and replace punctuation/hyphens with spaces."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)  # punctuation → space
    text = re.sub(r"\s+", " ", text)       # collapse whitespace
    return text.strip()

def contains_keyword(text: str) -> bool:
    """Return True if normalized text matches any keyword pattern."""
    normalized = normalize(text)
    return any(pattern.search(normalized) for pattern in KEYWORD_PATTERNS)
```

Then in your existing `prioritise` method, replace the `words` set construction with a single call:

```python
def prioritise(self, ticket):
    if ticket.get("customer_tier") == "premium":
        return "HIGH"

    subject = ticket.get("subject", "")
    desc    = ticket.get("description", "")

    if contains_keyword(subject) or contains_keyword(desc):
        return "HIGH"
    if desc and desc.strip():
        return "MEDIUM"
    return "LOW"
```

**Behavior after this change:**

| Input                     | Before                 | After                           |
| ------------------------- | ---------------------- | ------------------------------- |
| `"can not log in"`      | MEDIUM                 | HIGH                            |
| `"broken."`             | MEDIUM                 | HIGH                            |
| `"system-down"`         | MEDIUM                 | HIGH                            |
| `"download failed"`     | HIGH (down)            | HIGH (failed — correct reason) |
| `"download the report"` | HIGH (false positive!) | MEDIUM (fixed)                  |

The last row is the most important one — your current approach would match `"down"` inside `"download"` if you were ever doing substring matching. The `\b` boundary in the regex prevents that.

**What you kept, changed, or rejected — and why**
I kept Option A — Normalize + Expand keyword list, because it felt simple, predictable and easy to implement and audit.
I changed the implementation a little to also match multi word phrases like "cannot" with "can not" like so

MULTI_WORD_PHRASES= ["can not", "cannot"]

KEYWORDS= {"urgent", "cant", "can't", "broken", "down", "failed", "failing", "failure" }

---

### Interaction 3

**What you asked the AI to help with**

**Prompt:**

I have a Python ticket processing script that currently runs on in-memory test data (a Python list/dict). I want to modify it so it reads input from a JSON file instead.

Here is my current code:

```python
#copied my current ticket_router.py file here which earlier run mock data pasted in the same file
```

Do the following:

1. Minimal Change Requirement

* Modify my script to read tickets from a `.json` file instead of hardcoded test cases
* Do NOT change my core logic (priority, routing, keyword rules)

2. Input Format

Assume the JSON file looks like this:

```json
{
  "tickets": [
    {
      "id": "T-1001",
      "customer_id": "C-4421",
      "customer_tier": "premium",
      "subject": "Cannot log in",
      "description": "Unable to access account"
    }
  ]
}
```

3. Required Changes

* Add file reading using Python (`open`, `json.load`)
* Extract `tickets` array safely
* Handle missing file or invalid JSON gracefully (basic error handling only)
* Pass the parsed tickets into my existing `process_tickets()` function

4. Output

* Keep my existing output format unchanged
* No changes to priority/routing logic
* Only modify input ingestion layer

5. Edge Handling

Briefly handle:

* File not found
* Invalid JSON structure
* Missing `"tickets"` key

Constraints

* No framework usage
* No redesign of architecture
* Keep changes minimal and production-sensible
* Only focus on input pipeline

---

**What it gave you**

Welcome to the team! It’s a classic "scaling pains" problem you’ve got there. Moving from manual triaging to an automated router is going to save the support team a massive amount of headache.

To modify your `TicketProcessor` to read from a JSON file, you'll need to use Python's built-in `json` module. I’ve refactored your code into a executable script that includes a file-loading method, improved error handling for file I/O, and the test cases you requested.

### Modified `ticket_router.py`

**Python**

```
import json
import string
import os

class TicketProcessor:
    MULTI_WORD_PHRASES = ["can not", "cannot"]
    KEYWORDS = {
        "urgent", "cant", "can't", "broken", "down", "failed", "failing", "failure"
    }
    QUEUE_MAP = {
        "HIGH": "urgent-queue",
        "MEDIUM": "standard-queue",
        "LOW": "backlog-queue",
    }
    REQUIRED_FIELDS = {"customer_id", "id"}

    def _is_valid(self, ticket):
        if not isinstance(ticket, dict):
            return False, f"Ticket is not a dict: {ticket!r}"
        missing = self.REQUIRED_FIELDS - ticket.keys()
        if missing:
            return False, f"Missing required fields: {missing}"
        return True, None

    def prioritise(self, ticket):
        # 1. Check Premium Tier
        if ticket.get("customer_tier") == "premium":
            return "HIGH"

        subject = ticket.get("subject", "").lower()
        desc = ticket.get("description", "").lower()
        combined = f"{subject} {desc}"

        # 2. Check for "High" Keywords/Phrases
        if any(phrase in combined for phrase in self.MULTI_WORD_PHRASES):
            return "HIGH"

        words = {w.strip(string.punctuation) for w in combined.split()}
        if not words.isdisjoint(self.KEYWORDS):
            return "HIGH"

        # 3. Check for "Medium" (Has description) vs "Low" (No description)
        if desc and desc.strip():
            return "MEDIUM"
  
        return "LOW"

    def route(self, priority):
        return self.QUEUE_MAP.get(priority, "backlog-queue")

    def process_from_file(self, file_path):
        """Reads JSON file, processes tickets, and prints results."""
        try:
            if not os.path.exists(file_path):
                print(f"Error: File '{file_path}' not found.")
                return

            with open(file_path, 'r') as f:
                data = json.load(f)
      
            tickets = data.get("tickets", [])
            return self.process_tickets(tickets)

        except json.JSONDecodeError:
            print(f"Error: Failed to decode JSON from '{file_path}'.")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")

    def process_tickets(self, tickets):
        results = []
        row_format = "{:<10} {:<12} {:<10} {}"
        print(row_format.format("TICKET", "CUSTOMER", "PRIORITY", "QUEUE"))
        print("-" * 50)

        for ticket in tickets:
            valid, reason = self._is_valid(ticket)
            if not valid:
                print(f"[SKIPPED] {reason}")
                continue

            priority = self.prioritise(ticket)
            queue = self.route(priority)

            print(row_format.format(
                ticket.get("id"),
                ticket.get("customer_id"),
                priority,
                queue
            ))

            results.append({
                "ticket_id": ticket.get("id"),
                "priority": priority,
                "queue": queue
            })
        return results

if __name__ == "__main__":
    # For PoC purposes, we create a temporary dummy file to demonstrate functionality
    dummy_filename = "data.json"
    with open(dummy_filename, "w") as f:
        json.dump({
            "tickets": [
                {
                    "id": "T-1001",
                    "customer_id": "C-4421",
                    "customer_tier": "premium",
                    "subject": "Cannot log in",
                    "description": "Urgent help needed",
                    "submitted_at": "2026-03-15T09:32:00Z"
                },
                {
                    "id": "T-1003",
                    "customer_id": "C-2233",
                    "customer_tier": "standard",
                    "subject": "Billing question"
                    # Edge case: No description field
                }
            ]
        }, f)

    processor = TicketProcessor()
    processor.process_from_file(dummy_filename)
```

---

### Logic & Edge Case Breakdown

I've integrated the file reading into a method called `process_from_file`. Here is how it addresses your requirements:

* **JSON Integration:** Uses `with open() as f:` to ensure the file handle is closed safely, even if an error occurs.
* **Path Validation:** Checks if the file exists before attempting to read, preventing a crash.
* **Priority Rule Logic:**
  * **High:** It checks the `customer_tier` first. Even if no keywords are found, "premium" status triggers "HIGH". It then checks for your multi-word phrases and single keywords using set intersections (which is much faster than nested loops).
  * **Medium/Low:** I used `.strip()` on the description. If a ticket has a description field that is just empty spaces (`" "`), it will correctly be downgraded to **LOW** (backlog).

### Test Case Results

| **Scenario**   | **Input Detail**                                    | **Expected Result**            |
| -------------------- | --------------------------------------------------------- | ------------------------------------ |
| **Happy Path** | Premium customer with "Cannot" in subject.                | **HIGH**/`urgent-queue`      |
| **Edge Case**  | Standard customer, missing `description`field entirely. | **LOW**/`backlog-queue`      |
| **Edge Case**  | Ticket missing `customer_id`(Schema violation).         | **SKIPPED**(Logged to console) |

### How to use this:

1. Save the code as `ticket_router.py`.
2. Ensure you have a file named `data.json` in the same folder.
3. Run it via terminal: `python ticket_router.py`.

Does the logic for the "Medium" priority (non-empty descriptions) align with how your support team currently defines a "complete" ticket?

**What you kept, changed, or rejected — and why**

I later asked AI to separate the data and logic. I asked it to instead move the json data in a separate json file and then read that file in the python script which the challenge requires.
