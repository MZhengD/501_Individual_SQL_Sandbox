CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('ORD-05-001', '1', 'Customer 01', '112.00', 'PAID'),
('ORD-05-002', '1', 'Customer 02', '119.00', 'PENDING'),
('ORD-05-003', '1', 'Customer 03', '126.00', 'PAID'),
('ORD-05-004', '1', 'Customer 04', '133.00', 'PENDING'),
('ORD-05-005', '1', 'Customer 05', '140.00', 'PAID'),
('ORD-05-006', '1', 'Customer 06', '147.00', 'PENDING'),
('ORD-05-007', '1', 'Customer 07', '154.00', 'PAID'),
('ORD-05-008', '1', 'Customer 08', '161.00', 'PENDING'),
('ORD-05-009', '1', 'Customer 09', '168.00', 'PAID'),
('ORD-05-010', '1', 'Customer 10', '175.00', 'PENDING'),
('ORD-05-006', '1', 'Duplicate row 5', '147.00', 'PENDING');
