CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('ORD-03-001', '1', 'Customer 01', '110.00', 'PAID'),
('ORD-03-002', '1', 'Customer 02', '117.00', 'PENDING'),
('ORD-03-003', '1', 'Customer 03', '124.00', 'PAID'),
('ORD-03-004', '1', 'Customer 04', '131.00', 'PENDING'),
('ORD-03-005', '1', 'Customer 05', '138.00', 'PAID'),
('ORD-03-006', '1', 'Customer 06', '145.00', 'PENDING'),
('ORD-03-007', '1', 'Customer 07', '152.00', 'PAID'),
('ORD-03-008', '1', 'Customer 08', '159.00', 'PENDING'),
('ORD-03-009', '1', 'Customer 09', '166.00', 'PAID'),
('ORD-03-010', '1', 'Customer 10', '173.00', 'PENDING'),
('ORD-03-004', '1', 'Duplicate row 3', '131.00', 'PENDING');
