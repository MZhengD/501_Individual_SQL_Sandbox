CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('ORD-04-001', '1', 'Customer 01', '111.00', 'PAID'),
('ORD-04-002', '1', 'Customer 02', '118.00', 'PENDING'),
('ORD-04-003', '1', 'Customer 03', '125.00', 'PAID'),
('ORD-04-004', '1', 'Customer 04', '132.00', 'PENDING'),
('ORD-04-005', '1', 'Customer 05', '139.00', 'PAID'),
('ORD-04-006', '1', 'Customer 06', '146.00', 'PENDING'),
('ORD-04-007', '1', 'Customer 07', '153.00', 'PAID'),
('ORD-04-008', '1', 'Customer 08', '160.00', 'PENDING'),
('ORD-04-009', '1', 'Customer 09', '167.00', 'PAID'),
('ORD-04-010', '1', 'Customer 10', '174.00', 'PENDING'),
('ORD-04-005', '1', 'Customer 05', '139.00', 'DUPLICATE');
