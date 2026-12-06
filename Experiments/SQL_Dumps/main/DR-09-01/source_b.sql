CREATE TABLE orders (
  order_id TEXT,
  line_id TEXT,
  customer TEXT,
  amount TEXT,
  status TEXT
);
INSERT INTO orders (order_id, line_id, customer, amount, status) VALUES
('COM-01-01', '1', 'Buyer 1', '11.00', 'PAID'),
('COM-01-01', '2', 'Buyer 1', '21.00', 'PAID'),
('COM-01-02', '1', 'Buyer 2', '21.00', 'PAID'),
('COM-01-02', '2', 'Buyer 2', '41.00', 'PAID'),
('COM-01-03', '1', 'Buyer 3', '31.00', 'PAID'),
('COM-01-03', '2', 'Buyer 3', '61.00', 'PAID'),
('COM-01-04', '1', 'Buyer 4', '41.00', 'PAID'),
('COM-01-04', '2', 'Buyer 4', '81.00', 'PAID'),
('COM-01-05', '1', 'Buyer 5', '51.00', 'PAID'),
('COM-01-05', '2', 'Buyer 5', '101.00', 'PAID');
