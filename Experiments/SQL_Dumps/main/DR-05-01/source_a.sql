CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('ORD-01-001', '1', 'Customer 01', '108.00', 'PAID'),
('ORD-01-002', '1', 'Customer 02', '115.00', 'PENDING'),
('ORD-01-003', '1', 'Customer 03', '122.00', 'PAID'),
('ORD-01-004', '1', 'Customer 04', '129.00', 'PENDING'),
('ORD-01-005', '1', 'Customer 05', '136.00', 'PAID'),
('ORD-01-006', '1', 'Customer 06', '143.00', 'PENDING'),
('ORD-01-007', '1', 'Customer 07', '150.00', 'PAID'),
('ORD-01-008', '1', 'Customer 08', '157.00', 'PENDING'),
('ORD-01-009', '1', 'Customer 09', '164.00', 'PAID'),
('ORD-01-010', '1', 'Customer 10', '171.00', 'PENDING'),
('ORD-01-002', '1', 'Duplicate row 1', '115.00', 'PENDING');
