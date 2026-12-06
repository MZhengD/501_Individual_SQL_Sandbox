CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('ORD-02-001', '1', 'Customer 01', '109.00', 'PAID'),
('ORD-02-002', '1', 'Customer 02', '116.00', 'PENDING'),
('ORD-02-003', '1', 'Customer 03', '123.00', 'PAID'),
('ORD-02-004', '1', 'Customer 04', '130.00', 'PENDING'),
('ORD-02-005', '1', 'Customer 05', '137.00', 'PAID'),
('ORD-02-006', '1', 'Customer 06', '144.00', 'PENDING'),
('ORD-02-007', '1', 'Customer 07', '151.00', 'PAID'),
('ORD-02-008', '1', 'Customer 08', '158.00', 'PENDING'),
('ORD-02-009', '1', 'Customer 09', '165.00', 'PAID'),
('ORD-02-010', '1', 'Customer 10', '172.00', 'PENDING'),
('ORD-02-003', '1', 'Customer 03', '123.00', 'DUPLICATE');
