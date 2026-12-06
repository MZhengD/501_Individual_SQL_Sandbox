CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('ORD-06-001', '1', 'Customer 01', '113.00', 'PAID'),
('ORD-06-002', '1', 'Customer 02', '120.00', 'PENDING'),
('ORD-06-003', '1', 'Customer 03', '127.00', 'PAID'),
('ORD-06-004', '1', 'Customer 04', '134.00', 'PENDING'),
('ORD-06-005', '1', 'Customer 05', '141.00', 'PAID'),
('ORD-06-006', '1', 'Customer 06', '148.00', 'PENDING'),
('ORD-06-007', '1', 'Customer 07', '155.00', 'PAID'),
('ORD-06-008', '1', 'Customer 08', '162.00', 'PENDING'),
('ORD-06-009', '1', 'Customer 09', '169.00', 'PAID'),
('ORD-06-010', '1', 'Customer 10', '176.00', 'PENDING'),
('ORD-06-007', '1', 'Customer 07', '155.00', 'DUPLICATE');
