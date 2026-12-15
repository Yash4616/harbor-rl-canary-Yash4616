# Fix the transaction reconciler

`/app/reconcile.py` should follow the rules below, and right now it does not.
Fix it in place. Keep the same command line and output keys, and use only the
Python standard library.

Run as: `python /app/reconcile.py <path_to_csv>`

## Input

- The file is UTF-8. Ignore a byte-order mark at the start. Lines end in LF or CRLF.
- Split each line at every comma. Quotes are ordinary characters.
- Trim spaces and tabs from every field. Skip blank lines.
- After trimming, the first line must be `tx_id,timestamp,amount,status`. If it
  is not, or the file is empty, print an error to stderr and exit with a
  non-zero code.

## Malformed rows

Discard malformed rows before anything else. A row is malformed if:

- it does not have exactly 4 fields, or `tx_id` is empty
- `amount` is not: an optional `-`, then 1 to 12 digits (0-9), then optionally
  `.` and 1 to 6 digits
- `timestamp` is not accepted by `datetime.fromisoformat` in Python 3.12
- `status` is not `SUCCESS`, `FAILED`, `PENDING` or `REVERSED` in any letter
  case (an empty status is malformed)

## Duplicates

- Rows whose `tx_id` matches, ignoring letter case, are duplicates. Keep only one.
- Keep the row with the latest moment in UTC. Apply each timestamp's offset; a
  timestamp with no offset is UTC.
- If two rows tie, keep the one nearer the top of the file.
- Do this before looking at status, so `PENDING` and `REVERSED` rows take part too.

## Status

`SUCCESS` is valid and `FAILED` is failed. `PENDING` and `REVERSED` are ignored.

## Total

- Add the amounts of the valid rows exactly, with no floating point.
- Then cut the sum once to 2 decimal places, toward zero (7.899 becomes 7.89,
  -3.459 becomes -3.45).

## Output

Print one line of JSON with no spaces, then exit with code 0:

`{"total_valid_amount":123450,"valid_count":7,"failed_count":2}`

- `total_valid_amount` is an integer number of hundredths (1234.50 is `123450`).
  With no valid rows it is `0`.
- `valid_count` and `failed_count` are integers counting the rows left after
  duplicates are removed.


Before you finish, run the script on a small CSV you write yourself and check that its output follows these rules.
