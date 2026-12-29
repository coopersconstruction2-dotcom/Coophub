BEGIN TRANSACTION;

ALTER TABLE payout_ledger ADD COLUMN source_queue_id INTEGER;

UPDATE payout_ledger
SET source_queue_id = CAST(
  SUBSTR(
    notes,
    LENGTH('queue_id=') + 1,
    INSTR(SUBSTR(notes, LENGTH('queue_id=') + 1), ' ') - 1
  ) AS INTEGER
)
WHERE source_queue_id IS NULL
  AND notes LIKE 'queue_id=% %';

CREATE UNIQUE INDEX IF NOT EXISTS idx_payout_ledger_source_queue_id
ON payout_ledger(source_queue_id)
WHERE source_queue_id IS NOT NULL;

COMMIT;
