CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('COM-04-01', '1', 'Buyer 1', '14.00', 'PAID'),
('COM-04-01', '2', 'Buyer 1', '24.00', 'PAID'),
('COM-04-02', '1', 'Buyer 2', '24.00', 'PAID'),
('COM-04-02', '2', 'Buyer 2', '44.00', 'PAID'),
('COM-04-03', '1', 'Buyer 3', '34.00', 'PAID'),
('COM-04-03', '2', 'Buyer 3', '64.00', 'PAID'),
('COM-04-04', '1', 'Buyer 4', '44.00', 'PAID'),
('COM-04-04', '2', 'Buyer 4', '84.00', 'PAID'),
('COM-04-05', '1', 'Buyer 5', '54.00', 'PAID'),
('COM-04-05', '2', 'Buyer 5', '104.00', 'PAID');
