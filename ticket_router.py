import json
import string
import sys
from pathlib import Path


class TicketProcessor:
    MULTI_WORD_PHRASES = ["can not", "cannot"]
    KEYWORDS = {
        "urgent",
        "cant",
        "can't",
        "broken",
        "down",
        "failed",
        "failing",
        "failure",
    }
    QUEUE_MAP = {
        "HIGH": "urgent-queue",
        "MEDIUM": "standard-queue",
        "LOW": "backlog-queue",
    }

    REQUIRED_FIELDS = {"id", "customer_id"}

    def _is_valid(self, ticket):
        if not isinstance(ticket, dict):
            return False, f"ticket is not a dict: {ticket!r}"
        missing = self.REQUIRED_FIELDS - ticket.keys()
        if missing:
            return False, f"missing required fields: {missing}"
        return True, None

    def prioritise(self, ticket):
        if ticket.get("customer_tier") == "premium":
            return "HIGH"

        subject = (ticket.get("subject") or "").lower()
        desc = (ticket.get("description") or "").lower()
        combined = subject + " " + desc

        # Check multi-word phrases against raw text first
        if any(phrase in combined for phrase in self.MULTI_WORD_PHRASES):
            return "HIGH"

        # Then check single-word keywords against tokens
        words = set()
        for w in combined.split():
            words.add(w.strip(string.punctuation))

        if not words.isdisjoint(self.KEYWORDS):
            return "HIGH"
        if desc.strip():
            return "MEDIUM"
        return "LOW"

    def route(self, priority):
        return self.QUEUE_MAP[priority]

    def process_tickets(self, tickets):
        results = []

        for ticket in tickets:
            valid, reason = self._is_valid(ticket)
            if not valid:
                print(f"[SKIPPED] {reason}")
                continue

            priority = self.prioritise(ticket)
            results.append(
                {
                    "ticket_id": ticket["id"],
                    "customer_id": ticket["customer_id"],
                    "priority": priority,
                    "queue": self.route(priority),
                }
            )
        return results

    def print_results(self, results):
        row_format = "{:<10} {:<12} {:<10} {}"
        header = row_format.format("TICKET", "CUSTOMER", "PRIORITY", "QUEUE")

        print(header)
        print("-" * len(header))

        for result in results:
            print(
                row_format.format(
                    result["ticket_id"],
                    result["customer_id"],
                    result["priority"],
                    result["queue"],
                )
            )

    def load_tickets_from_file(self, filename):
        try:
            with open(filename, "r") as f:
                data = json.load(f)

            tickets = data.get("tickets", [])
            return tickets

        except FileNotFoundError:
            print(f"Error: The file '{filename}' was not found.")
        except json.JSONDecodeError:
            print(f"Error: '{filename}' is not a valid JSON file.")
        except Exception as e:
            print(f"An unexpected error occurred: {e}")


def test_happy_path():
    processor = TicketProcessor()
    tickets = [
        {
            "id": "T-1001",
            "customer_id": "C-4421",
            "customer_tier": "premium",
            "subject": "Dashboard loads slowly",
            "description": "The dashboard takes 30 seconds to load.",
            "submitted_at": "2026-03-15T09:32:00Z",
        },
        {
            "id": "T-1002",
            "customer_id": "C-8810",
            "customer_tier": "standard",
            "subject": "How do I export a report?",
            "description": "I cannot find the export button on the reports page.",
            "submitted_at": "2026-03-15T09:45:00Z",
        },
        {
            "id": "T-1003",
            "customer_id": "C-2233",
            "customer_tier": "standard",
            "subject": "Billing question",
            "submitted_at": "2026-03-15T10:01:00Z",
        },
    ]

    results = processor.process_tickets(tickets)

    assert len(results) == 3, f"expected 3 processed tickets, got {len(results)}"
    assert results[0]["priority"] == "HIGH", (
        f"T-1001: expected HIGH, got {results[0]['priority']}"
    )
    assert results[0]["queue"] == "urgent-queue", (
        f"T-1001: expected urgent-queue, got {results[0]['queue']}"
    )
    assert results[1]["priority"] == "HIGH", (
        f"T-1002: expected HIGH, got {results[1]['priority']}"
    )
    assert results[1]["queue"] == "urgent-queue", (
        f"T-1002: expected urgent-queue, got {results[1]['queue']}"
    )
    assert results[2]["priority"] == "LOW", (
        f"T-1003: expected LOW, got {results[2]['priority']}"
    )
    assert results[2]["queue"] == "backlog-queue", (
        f"T-1003: expected backlog-queue, got {results[2]['queue']}"
    )
    processor.print_results(results)


def test_missing_description():
    processor = TicketProcessor()
    tickets = [
        {
            "id": "T-2001",
            "customer_id": "C-9001",
            "customer_tier": "standard",
            "subject": "General inquiry",
            "submitted_at": "2026-03-15T11:00:00Z",
        }
    ]

    results = processor.process_tickets(tickets)

    assert results[0]["priority"] == "LOW", (
        f"T-2001: expected LOW, got {results[0]['priority']}"
    )
    assert results[0]["queue"] == "backlog-queue", (
        f"T-2001: expected backlog-queue, got {results[0]['queue']}"
    )
    processor.print_results(results)


def test_unknown_tier():
    processor = TicketProcessor()
    tickets = [
        {
            "id": "T-2002",
            "customer_id": "C-9002",
            "customer_tier": "enterprise",
            "subject": "Feature request",
            "description": "Would love a dark mode option.",
            "submitted_at": "2026-03-15T11:01:00Z",
        }
    ]

    results = processor.process_tickets(tickets)

    assert results[0]["priority"] == "MEDIUM", (
        f"T-2002: expected MEDIUM, got {results[0]['priority']}"
    )
    assert results[0]["queue"] == "standard-queue", (
        f"T-2002: expected standard-queue, got {results[0]['queue']}"
    )
    processor.print_results(results)


def test_null_description():
    processor = TicketProcessor()
    tickets = [
        {
            "id": "T-2003",
            "customer_id": "C-9003",
            "customer_tier": "standard",
            "subject": "Billing question",
            "description": None,
            "submitted_at": "2026-03-15T11:02:00Z",
        }
    ]

    results = processor.process_tickets(tickets)

    assert results[0]["priority"] == "LOW", (
        f"T-2003: expected LOW, got {results[0]['priority']}"
    )
    assert results[0]["queue"] == "backlog-queue", (
        f"T-2003: expected backlog-queue, got {results[0]['queue']}"
    )
    processor.print_results(results)


def run_tests():
    tests = [
        ("happy path", test_happy_path),
        ("missing description", test_missing_description),
        ("unknown tier", test_unknown_tier),
        ("null description", test_null_description),
    ]

    for label, test in tests:
        test()
        print(f"PASS: {label}")

    print(f"\nAll {len(tests)} tests passed.")


def main():
    if len(sys.argv) < 2:
        run_tests()
        return 0

    if sys.argv[1] == "--test":
        run_tests()
        return 0

    ticket_file = Path(sys.argv[1])
    if not ticket_file.exists():
        print(f"Error: file not found — {ticket_file}")
        return 1

    processor = TicketProcessor()
    raw_tickets = processor.load_tickets_from_file(ticket_file)
    if raw_tickets is None:
        return 1

    results = processor.process_tickets(raw_tickets)
    processor.print_results(results)

    print(f"\nProcessed {len(results)} ticket(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
