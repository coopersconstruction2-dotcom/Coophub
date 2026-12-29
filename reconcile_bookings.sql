BEGIN TRANSACTION;

UPDATE bookings
SET status = 'cancelled'
WHERE id IN (1, 2)
  AND client_name = 'Test Client'
  AND tx_ref IN ('CASHAPP-VERIFY-001', 'CASHAPP-VERIFY-002');

UPDATE slots
SET status = 'open'
WHERE id = 4
  AND NOT EXISTS (
    SELECT 1 FROM bookings
    WHERE slot_id = 4
      AND status = 'paid_deposit'
      AND tx_ref IS NOT NULL
      AND TRIM(tx_ref) != ''
  );

COMMIT;
