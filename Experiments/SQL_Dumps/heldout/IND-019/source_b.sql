CREATE TABLE orders (
  record_key TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (record_key, customer, amount, status) VALUES
('IND-019-U01', 'Customer-01', '103.00', 'PAID'),
('IND-019-U02', 'Customer-02', '106.00', 'PENDING'),
('IND-019-U03', 'Customer-03', '109.00', 'PAID'),
('IND-019-U04', 'Customer-04', '112.00', 'PENDING'),
('IND-019-U05', 'Customer-05', '115.00', 'PAID'),
('IND-019-DUP', 'Duplicate-Customer-1', '77.00', 'OPEN'),
('IND-019-DUP', 'Duplicate-Customer-2', '77.00', 'OPEN');
