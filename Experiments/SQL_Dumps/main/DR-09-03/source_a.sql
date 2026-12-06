CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('COM-03-01', '1', 'Buyer 1', '13.00', 'PAID'),
('COM-03-01', '2', 'Buyer 1', '23.00', 'PAID'),
('COM-03-02', '1', 'Buyer 2', '23.00', 'PAID'),
('COM-03-02', '2', 'Buyer 2', '43.00', 'PAID'),
('COM-03-03', '1', 'Buyer 3', '33.00', 'PAID'),
('COM-03-03', '2', 'Buyer 3', '63.00', 'PAID'),
('COM-03-04', '1', 'Buyer 4', '43.00', 'PAID'),
('COM-03-04', '2', 'Buyer 4', '83.00', 'PAID'),
('COM-03-05', '1', 'Buyer 5', '53.00', 'PAID'),
('COM-03-05', '2', 'Buyer 5', '103.00', 'PAID');
