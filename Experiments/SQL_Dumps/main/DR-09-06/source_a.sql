CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('COM-06-01', '1', 'Buyer 1', '16.00', 'PAID'),
('COM-06-01', '2', 'Buyer 1', '26.00', 'PAID'),
('COM-06-02', '1', 'Buyer 2', '26.00', 'PAID'),
('COM-06-02', '2', 'Buyer 2', '46.00', 'PAID'),
('COM-06-03', '1', 'Buyer 3', '36.00', 'PAID'),
('COM-06-03', '2', 'Buyer 3', '66.00', 'PAID'),
('COM-06-04', '1', 'Buyer 4', '46.00', 'PAID'),
('COM-06-04', '2', 'Buyer 4', '86.00', 'PAID'),
('COM-06-05', '1', 'Buyer 5', '56.00', 'PAID'),
('COM-06-05', '2', 'Buyer 5', '106.00', 'PAID');
