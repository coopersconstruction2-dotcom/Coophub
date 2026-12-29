PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;
CREATE TABLE slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lane_name TEXT NOT NULL,
                region TEXT NOT NULL,
                start_label TEXT NOT NULL,
                deposit_cents INTEGER NOT NULL CHECK (deposit_cents > 0),
                total_cents INTEGER NOT NULL CHECK (total_cents >= deposit_cents),
                status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'held', 'booked'))
            );
INSERT INTO slots VALUES(4,'Studio Session Lane','Global / Online','Top of Next Hour',5000,15000,'open');
INSERT INTO slots VALUES(5,'Workspace & Ops Lane','Central / Remote','Next Available Hour',4000,12000,'open');
INSERT INTO slots VALUES(6,'Priority Sprint Lane','Global / Remote','Scheduled Block',7500,22500,'open');
COMMIT;
