CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('COM-02-01', '1', 'Buyer 1', '12.00', 'PAID'),
('COM-02-01', '2', 'Buyer 1', '22.00', 'PAID'),
('COM-02-02', '1', 'Buyer 2', '22.00', 'PAID'),
('COM-02-02', '2', 'Buyer 2', '42.00', 'PAID'),
('COM-02-03', '1', 'Buyer 3', '32.00', 'PAID'),
('COM-02-03', '2', 'Buyer 3', '62.00', 'PAID'),
('COM-02-04', '1', 'Buyer 4', '42.00', 'PAID'),
('COM-02-04', '2', 'Buyer 4', '82.00', 'PAID'),
('COM-02-05', '1', 'Buyer 5', '52.00', 'PAID'),
('COM-02-05', '2', 'Buyer 5', '102.00', 'PAID');
